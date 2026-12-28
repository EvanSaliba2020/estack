#!/usr/bin/env python3
"""Read-only pre-flight digest generator for weekly autonomous `stack-radar` runs.

Never modifies files or pulls upstream automatically. Collects:
  1. Upstream `pstack` commit delta (`HEAD..origin/main`)
  2. `doctor.py` installation health status
  3. 30-day local model scorecard & failover signals (`telemetry.py`)
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def check_upstream_pstack(stack_dir: Path, skip_fetch: bool = False) -> dict[str, Any]:
    up_dir = stack_dir / "upstream-pstack"
    if not (up_dir / ".git").exists():
        return {"ok": False, "error": f"Missing upstream repo at {up_dir}", "commits": [], "files": []}

    fetch_note = ""
    if not skip_fetch:
        try:
            p = subprocess.run(
                ["git", "-C", str(up_dir), "fetch", "--quiet", "origin"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if p.returncode != 0:
                fetch_note = f"fetch skipped/failed: {(p.stderr or p.stdout).strip()}"
        except Exception as exc:
            fetch_note = f"fetch skipped: {exc}"

    commits: list[str] = []
    changed_files: list[str] = []
    try:
        log_p = subprocess.run(
            ["git", "-C", str(up_dir), "log", "--oneline", "HEAD..origin/main"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if log_p.returncode == 0:
            commits = [ln.strip() for ln in log_p.stdout.splitlines() if ln.strip()]
        if commits:
            diff_p = subprocess.run(
                ["git", "-C", str(up_dir), "diff", "--name-only", "HEAD..origin/main"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if diff_p.returncode == 0:
                changed_files = [ln.strip() for ln in diff_p.stdout.splitlines() if ln.strip()]
    except Exception as exc:
        fetch_note = f"git inspect failed: {exc}"

    return {
        "ok": True,
        "fetchNote": fetch_note,
        "commits": commits,
        "files": changed_files,
    }


def check_doctor(stack_dir: Path) -> dict[str, Any]:
    doc = stack_dir / "scripts" / "doctor.py"
    if not doc.is_file():
        return {"ok": False, "summary": "doctor.py missing", "failures": ["scripts/doctor.py missing"]}
    p = subprocess.run(
        [sys.executable, str(doc), str(stack_dir)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    failures = [ln.strip() for ln in p.stdout.splitlines() if ln.strip().startswith("[FAIL]")]
    ok_count = sum(1 for ln in p.stdout.splitlines() if ln.strip().startswith("[OK"))
    return {
        "ok": p.returncode == 0,
        "passed": ok_count,
        "failures": failures,
    }


def check_telemetry(stack_dir: Path, days: int = 30) -> dict[str, Any]:
    tel_script = stack_dir / "scripts" / "telemetry.py"
    ledger = stack_dir / "telemetry.jsonl"
    if not tel_script.is_file():
        return {"totalEvents": 0, "counts": {}, "signals": [], "models": []}
    spec = importlib.util.spec_from_file_location("estack_telemetry", str(tel_script))
    if spec is None or spec.loader is None:
        return {"totalEvents": 0, "counts": {}, "signals": [], "models": []}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    events = mod.load_events(ledger, days=days)
    return mod.summarize_events(events)


def render_markdown(stack_dir: Path, upstream: dict[str, Any], doctor: dict[str, Any], tel: dict[str, Any]) -> str:
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    cfg = json.loads((stack_dir / "models.json").read_text(encoding="utf-8")) if (stack_dir / "models.json").is_file() else {}
    last_eval = cfg.get("lastEvaluated", "unknown")

    lines = [
        f"# estack Weekly Radar Pre-Flight Digest ({today})",
        "",
        "## 1. Stack Health (`doctor.py`)",
        f"- Status: **{'ALL CHECKS PASSED' if doctor['ok'] else 'ISSUES FOUND'}** ({doctor.get('passed', 0)} OK, {len(doctor.get('failures', []))} FAIL)",
    ]
    for f in doctor.get("failures", []):
        lines.append(f"  - `{f}`")

    lines.extend([
        "",
        "## 2. Upstream `pstack` Delta (`HEAD..origin/main`)",
    ])
    if not upstream.get("ok"):
        lines.append(f"- {upstream.get('error')}")
    else:
        if upstream.get("fetchNote"):
            lines.append(f"- Note: {upstream['fetchNote']}")
        commits = upstream.get("commits") or []
        if not commits:
            lines.append("- Up to date (0 new upstream commits).")
        else:
            lines.append(f"- **{len(commits)} new commit(s)** available (run `update-pstack.sh` only after user approval):")
            for c in commits[:15]:
                lines.append(f"  - `{c}`")
            files = upstream.get("files") or []
            skill_changes = [f for f in files if f.startswith("skills/") or f.startswith("playbooks/")]
            if skill_changes:
                lines.append(f"- Touched skills/playbooks ({len(skill_changes)} files): " + ", ".join(f"`{x}`" for x in skill_changes[:12]))

    c = tel.get("counts") or {}
    lines.extend([
        "",
        f"## 3. Local Telemetry Scorecard (30d, models last evaluated `{last_eval}`)",
        f"- Total events: **{tel.get('totalEvents', 0)}** (tasks={c.get('task_complete', 0)}, failovers={c.get('failover', 0)}, review_catches={c.get('review_catch', 0)}, unsticks={c.get('unstick', 0)}, arena_wins={c.get('arena_win', 0)})",
    ])
    signals = tel.get("signals") or []
    if signals:
        for s in signals:
            lines.append(f"- Signal: {s}")
    else:
        lines.append("- No failover/anomaly signals triggered.")

    lines.extend([
        "",
        "## Next Step",
        "- Combine this pre-flight report with live harness release checks (`search_web`) and present an approve-or-skip digest. Do not modify `~/.agent-stack/` without explicit user approval.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate read-only weekly stack-radar pre-flight digest.")
    parser.add_argument("stack_dir", nargs="?", default=str(Path.home() / ".agent-stack"))
    parser.add_argument("--skip-fetch", action="store_true", help="Skip git fetch (offline/CI mode)")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    args = parser.parse_args()

    stack_dir = Path(args.stack_dir).expanduser().resolve()
    upstream = check_upstream_pstack(stack_dir, skip_fetch=args.skip_fetch)
    doctor = check_doctor(stack_dir)
    tel = check_telemetry(stack_dir)

    if args.json:
        print(json.dumps({"upstream": upstream, "doctor": doctor, "telemetry": tel}, indent=2))
    else:
        print(render_markdown(stack_dir, upstream, doctor, tel))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
