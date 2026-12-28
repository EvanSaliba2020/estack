#!/usr/bin/env python3
"""Opt-in per-repo PostToolUse fast verification hook for Antigravity, Claude Code, and Codex.

Dormant by default (<15ms no-op) unless the edited repository contains
`.agents/verify-fast.json`. When opted in, runs fast (<3s) typecheck/lint checks
matching the edited file extension and feeds compiler errors right back to the
worker before review.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional


def find_repo_config(start_dir: Path) -> Optional[tuple[Path, Path]]:
    cur = start_dir.resolve()
    for candidate in (cur, *cur.parents):
        cfg = candidate / ".agents" / "verify-fast.json"
        if cfg.is_file():
            return candidate, cfg
        if (candidate / ".git").exists():
            # Stop walking above the git root
            return None
    return None


def extract_edited_path(payload: dict[str, Any]) -> str:
    if isinstance(payload.get("toolCall"), dict):
        args = payload["toolCall"].get("args") or {}
        if isinstance(args, dict):
            for key in ("Path", "TargetFile", "path", "file_path"):
                val = args.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        for key in ("file_path", "path", "TargetFile"):
            val = tool_input.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return ""


def trim_output(text: str, max_lines: int = 28, max_chars: int = 2200) -> str:
    lines = [ln.rstrip() for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) > max_lines:
        lines = lines[:max_lines] + [f"... ({len(lines) - max_lines} more lines truncated)"]
    joined = "\n".join(lines)
    if len(joined) > max_chars:
        joined = joined[:max_chars] + "\n... (truncated)"
    return joined


def run_checks(repo_root: Path, cfg_path: Path, edited_file: str = "", run_all: bool = False) -> Optional[str]:
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    if not isinstance(cfg, dict) or cfg.get("enabled", True) is False:
        return None

    checks = cfg.get("checks") or []
    if not isinstance(checks, list) or not checks:
        return None

    timeout_s = int(cfg.get("timeoutSeconds") or 15)
    ext = Path(edited_file).suffix.lower() if edited_file else ""

    failures: list[str] = []
    for chk in checks:
        if not isinstance(chk, dict):
            continue
        cmd = str(chk.get("command") or "").strip()
        if not cmd:
            continue
        name = str(chk.get("name") or cmd)
        exts = chk.get("extensions") or []
        if not run_all and exts and ext:
            norm_exts = {str(e).lower() if str(e).startswith(".") else f".{str(e).lower()}" for e in exts}
            if ext not in norm_exts:
                continue
        elif not run_all and exts and not ext:
            continue

        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            failures.append(f"[{name}] timed out after {timeout_s}s: `{cmd}`")
            continue
        except Exception as exc:
            failures.append(f"[{name}] failed to execute `{cmd}`: {exc}")
            continue

        if proc.returncode != 0:
            combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part and part.strip())
            trimmed = trim_output(combined) or f"exited with code {proc.returncode}"
            failures.append(f"[{name}] `{cmd}` failed (exit {proc.returncode}):\n{trimmed}")

    if not failures:
        return None
    return "\n\n".join(failures)


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("--run-all", "-h", "--help"):
        parser = argparse.ArgumentParser(description="Run .agents/verify-fast.json checks manually.")
        parser.add_argument("--run-all", action="store_true", help="Run all configured checks for the repo")
        parser.add_argument("repo_dir", nargs="?", default=".", help="Repository directory")
        args = parser.parse_args()
        found = find_repo_config(Path(args.repo_dir))
        if not found:
            print("No .agents/verify-fast.json found (opt-in disabled for this repo).")
            return 0
        repo_root, cfg_path = found
        err = run_checks(repo_root, cfg_path, run_all=True)
        if err:
            print(err, file=sys.stderr)
            return 1
        print(f"verify-fast OK ({cfg_path})")
        return 0

    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    is_antigravity = isinstance(payload.get("toolCall"), dict)

    # Skip if the tool call itself errored
    if payload.get("error"):
        if is_antigravity:
            print("{}")
        return 0

    edited_file = extract_edited_path(payload)
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else os.getcwd()

    start_dir = Path(cwd)
    if edited_file:
        ep = Path(edited_file)
        if not ep.is_absolute():
            ep = start_dir / ep
        if ep.parent.exists():
            start_dir = ep.parent

    found = find_repo_config(start_dir)
    if not found:
        if is_antigravity:
            print("{}")
        return 0

    repo_root, cfg_path = found
    err = run_checks(repo_root, cfg_path, edited_file=edited_file, run_all=False)
    if not err:
        if is_antigravity:
            print("{}")
        return 0

    msg = f"File edit applied, but fast auto-verify (.agents/verify-fast.json) FAILED:\n{err}"
    if is_antigravity:
        print(json.dumps({"overwriteResult": msg}))
        return 0

    # Claude Code & Codex PostToolUse: stderr + exit code 2 feeds errors directly to the model
    print(msg, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
