#!/usr/bin/env python3
"""Generate an interactive, animated estack live status HTML dashboard for T3 Code."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


sys.dont_write_bytecode = True
from doctor import check_install
from route import simulations, csv
from roster import validate_config
from telemetry import default_stack_dir, summary_for_stack


def provider_status(items, exclude):
    names = {"antigravity": "Antigravity", "claudeAgent": "Claude Code", "codex": "Codex"}
    by_id = {p["id"]: p for p in items}
    result = []
    for key, label in names.items():
        p = by_id.get(key, {})
        enabled = p.get("live") if isinstance(p.get("live"), bool) else None
        state = {None: "unknown", True: "enabled", False: "unavailable"}[enabled]
        if p.get("capped") is True:
            enabled, state = False, "quota reported"
        if key in exclude:
            enabled, state = False, "excluded"
        info = {"id": key, "name": label, "live": enabled, "state": state,
                "lastSuccess": p.get("lastSuccess")}
        if isinstance(p.get("models"), list):
            info["models"] = p["models"]
        result.append(info)
    return result


def run_git(workspace: Path, *args: str) -> str:
    try:
        p = subprocess.run(
            ["git", "-C", str(workspace), *args],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def parse_handoff(workspace: Path) -> dict:
    path = workspace / ".agents" / "handoff.md"
    if not path.is_file():
        return {"exists": False, "path": str(path), "sections": [], "raw": ""}
    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    sections = []
    cur_title = "Summary"
    cur_lines: list[str] = []
    for line in raw.splitlines():
        if line.startswith("## "):
            if cur_lines:
                sections.append({"title": cur_title, "body": "\n".join(cur_lines).strip()})
            cur_title = line[3:].strip()
            cur_lines = []
        elif not line.startswith("# "):
            cur_lines.append(line)
    if cur_lines:
        sections.append({"title": cur_title, "body": "\n".join(cur_lines).strip()})
    return {"exists": True, "path": str(path), "sections": sections, "raw": raw}


def parse_evolution(stack_dir: Path) -> list[dict]:
    evo_path = stack_dir / "EVOLUTION.md"
    if not evo_path.is_file():
        return []
    entries = []
    cur: dict | None = None
    bucket = "adopted"
    for line in evo_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("## "):
            if cur:
                entries.append(cur)
            cur = {"heading": line[3:].strip(), "adopted": [], "passed": []}
            bucket = "adopted"
        elif cur is not None:
            low = line.strip().lower()
            if low.startswith("### adopted"):
                bucket = "adopted"
            elif low.startswith("### passed"):
                bucket = "passed"
            elif line.startswith("- "):
                item = re.sub(r"\*\*(.+?)\*\*", r"\1", line[2:].strip())
                cur[bucket].append(item)
    if cur:
        entries.append(cur)
    return entries[:6]


def build_html(
    cfg: dict,
    providers: list[dict],
    handoff: dict,
    git_info: dict,
    evolution: list[dict],
    doctor: dict,
    telemetry: dict,
    routes: dict,
) -> str:
    payload = {
        "lastEvaluated": cfg.get("lastEvaluated", "unknown"),
        "roles": cfg.get("roles", {}),
        "providers": providers,
        "handoff": handoff,
        "git": git_info,
        "evolution": evolution,
        "doctor": doctor,
        "telemetry": telemetry,
        "routes": routes,
    }
    data_json = json.dumps(payload).replace("</", "<\\/")

    template = Path(__file__).resolve().parents[1] / "assets/status.html"
    return template.read_text(encoding="utf-8").replace("__ESTACK_DATA__", data_json)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render interactive estack status dashboard HTML.")
    parser.add_argument("--stack-dir", default=str(default_stack_dir()))
    parser.add_argument("--workspace", default=".")
    parser.add_argument(
        "--providers",
        default="[]",
        help="JSON array of provider IDs with optional live, models, capped and lastSuccess fields",
    )
    parser.add_argument("--exclude", type=csv, default=[], help="Excluded provider, vendor or model IDs")
    parser.add_argument("--out", default="", help="Optional output file path; defaults to stdout")
    args = parser.parse_args()

    stack_dir = Path(args.stack_dir).expanduser().resolve()
    workspace = Path(args.workspace).expanduser().resolve()

    doctor = check_install(stack_dir)
    providers = provider_status(json.loads(args.providers), args.exclude)
    try:
        cfg = json.loads((stack_dir / "models.json").read_text(encoding="utf-8"))
        validate_config(cfg)
        routes = simulations(cfg, providers, args.exclude)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        cfg, routes = {}, {}
    handoff = parse_handoff(workspace)
    branch = run_git(workspace, "rev-parse", "--abbrev-ref", "HEAD")
    dirty = run_git(workspace, "status", "--short")
    last_commit = run_git(workspace, "log", "-1", "--oneline")
    git_info = {
        "branch": branch,
        "dirtyCount": len([l for l in dirty.splitlines() if l.strip()]) if dirty else 0,
        "lastCommit": last_commit,
    }
    evolution = parse_evolution(stack_dir)
    telemetry = summary_for_stack(stack_dir)

    out_html = build_html(cfg, providers, handoff, git_info, evolution, doctor, telemetry, routes)
    if args.out:
        Path(args.out).write_text(out_html, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(out_html)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
