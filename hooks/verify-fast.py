#!/usr/bin/env python3
"""Opt-in per-repo PostToolUse fast verification hook for Antigravity, Claude Code, and Codex.

Dormant unless the edited repository contains .agents/verify-fast.json.
timeoutSeconds limits the whole invocation, including edits across repositories.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
from pathlib import Path
from time import monotonic
from typing import Any, NamedTuple, Optional


MAX_SECONDS = 15


class Check(NamedTuple):
    name: str
    command: str
    extensions: set[str]


def find_repo_config(start_dir: Path) -> Optional[Path]:
    if "\x00" in str(start_dir):
        return None
    cur = start_dir.resolve()
    for candidate in (cur, *cur.parents):
        cfg = candidate / ".agents" / "verify-fast.json"
        if cfg.is_file():
            return cfg
        if (candidate / ".git").exists():
            return None
    return None


def edited_paths(payload: dict[str, Any]) -> set[Path]:
    call = payload.get("toolCall")
    args = call.get("args") if isinstance(call, dict) else None
    tool_input = payload.get("tool_input")
    paths = set()
    for fields in (args, tool_input):
        if isinstance(fields, dict):
            for key in ("Path", "TargetFile", "path", "file_path"):
                value = fields.get(key)
                if isinstance(value, str) and value.strip():
                    paths.add(value.strip())
                    break

    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if isinstance(command, str):
        lines = command.strip().splitlines()
        if lines and lines[0] == "*** Begin Patch" and lines[-1] == "*** End Patch":
            headers = ("*** Add File: ", "*** Update File: ", "*** Delete File: ", "*** Move to: ")
            for line in lines[1:-1]:
                if line.startswith(headers):
                    value = line.partition(": ")[2].strip()
                    if value:
                        paths.add(value)
    return {Path(path) for path in paths if "\x00" not in path and Path(path).name}


def load_checks(cfg_path: Path) -> tuple[Optional[list[Check]], float]:
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or not isinstance(cfg.get("enabled", True), bool):
        raise ValueError("expected an object with an optional boolean enabled field")
    if not cfg.get("enabled", True):
        return None, MAX_SECONDS
    timeout = cfg.get("timeoutSeconds", MAX_SECONDS)
    if type(timeout) not in (int, float) or timeout <= 0 or not math.isfinite(timeout):
        raise ValueError("timeoutSeconds must be a positive finite number")
    if not isinstance(cfg.get("checks"), list):
        raise ValueError("checks must be a list")

    checks = []
    for index, item in enumerate(cfg["checks"]):
        if not isinstance(item, dict):
            raise ValueError(f"checks[{index}] must be an object")
        command = item.get("command")
        if not isinstance(command, str) or not command.strip():
            raise ValueError(f"checks[{index}] needs a command")
        extensions = item.get("extensions", [])
        if not isinstance(extensions, list) or any(
            not isinstance(ext, str) or not ext.strip().lstrip(".") for ext in extensions
        ):
            raise ValueError(f"checks[{index}].extensions must be a list of extensions")
        normalized = {"." + ext.strip().lstrip(".").lower() for ext in extensions}
        checks.append(Check(str(item.get("name") or command), command.strip(), normalized))
    return checks, timeout


def trim_output(text: str, max_lines: int = 28, max_chars: int = 2200) -> str:
    lines = [ln.rstrip() for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) > max_lines:
        lines = lines[:max_lines] + [f"... ({len(lines) - max_lines} more lines truncated)"]
    joined = "\n".join(lines)
    if len(joined) > max_chars:
        joined = joined[:max_chars] + "\n... (truncated)"
    return joined


def run_command(command: str, root: Path, deadline: float) -> tuple[int, str]:
    with subprocess.Popen(
        command, shell=True, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace", start_new_session=os.name != "nt",
    ) as proc:
        try:
            output, _ = proc.communicate(timeout=deadline - monotonic())
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                try:
                    subprocess.run(
                        ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1,
                    )
                except (OSError, subprocess.TimeoutExpired):
                    pass
                proc.kill()
            else:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            raise
        return proc.returncode, output


def run_checks(repos: dict[Path, set[str]], started: float, manual: bool) -> tuple[int, list[str]]:
    deadline = started + MAX_SECONDS
    failures = []
    pending = []
    for cfg_path, changed in repos.items():
        try:
            checks, seconds = load_checks(cfg_path)
        except (OSError, ValueError, OverflowError) as exc:
            failures.append(f"Invalid configuration {cfg_path}: {exc}")
            continue
        if checks is None:
            if manual:
                print(f"verify-fast skipped ({cfg_path}): disabled")
            continue
        if not manual and not changed:
            print(f"verify-fast skipped ({cfg_path}): no recognized edit paths", file=sys.stderr)
            continue
        matches = [c for c in checks if manual or not c.extensions or c.extensions & changed]
        if not matches:
            reason = "no matching checks" if checks else "no checks configured"
            print(f"verify-fast skipped ({cfg_path}): {reason}", file=sys.stdout if manual else sys.stderr)
            continue
        deadline = min(deadline, started + seconds)
        pending.extend((cfg_path.parent.parent, check) for check in matches)

    completed = 0
    for root, check in pending:
        label = f"{root} [{check.name}]"
        if monotonic() >= deadline:
            failures.append(f"{label} verify-fast timed out before running this check")
            break
        try:
            code, output = run_command(check.command, root, deadline)
        except subprocess.TimeoutExpired:
            failures.append(f"{label} timed out within the shared {deadline - started:g}s budget")
            break
        except (OSError, ValueError) as exc:
            failures.append(f"{label} failed to execute `{check.command}`: {exc}")
            continue
        completed += 1
        if code:
            message = trim_output(output) or f"exited with code {code}"
            failures.append(f"{label} `{check.command}` failed (exit {code}):\n{message}")

    return completed, failures


def main() -> int:
    started = monotonic()
    if len(sys.argv) > 1 and sys.argv[1] in ("--run-all", "-h", "--help"):
        parser = argparse.ArgumentParser(description="Run .agents/verify-fast.json checks manually.")
        parser.add_argument("--run-all", action="store_true", help="Run all configured checks for the repo")
        parser.add_argument("repo_dir", nargs="?", default=".", help="Repository directory")
        args = parser.parse_args()
        cfg = find_repo_config(Path(args.repo_dir))
        if not cfg:
            print("verify-fast skipped: no .agents/verify-fast.json found (opt-in disabled for this repo).")
            return 0
        completed, failures = run_checks({cfg: set()}, started, manual=True)
        if failures:
            print("\n\n".join(failures), file=sys.stderr)
            return 1
        if completed:
            print(f"verify-fast OK ({cfg})")
        return 0

    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    is_antigravity = isinstance(payload.get("toolCall"), dict)
    failures = []
    if not payload.get("error"):
        cwd = Path(payload["cwd"]) if isinstance(payload.get("cwd"), str) else Path.cwd()
        paths = edited_paths(payload)
        repos: dict[Path, set[str]] = {}
        for path in sorted(paths):
            cfg = find_repo_config((cwd / path).parent)
            if cfg:
                repos.setdefault(cfg, set()).add(path.suffix.lower())
        if not paths:
            cfg = find_repo_config(cwd)
            if cfg:
                repos[cfg] = set()
        if repos:
            _, failures = run_checks(repos, started, manual=False)

    if not failures:
        if is_antigravity:
            print("{}")
        return 0

    msg = "File edit applied, but fast auto-verify (.agents/verify-fast.json) FAILED:\n" + "\n\n".join(failures)
    if is_antigravity:
        print(json.dumps({"overwriteResult": msg}))
        return 0
    print(msg, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
