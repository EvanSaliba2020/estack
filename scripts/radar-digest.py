#!/usr/bin/env python3
"""Inspect estack without applying updates. Use --skip-fetch to leave Git metadata untouched."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from doctor import check_install
from telemetry import default_stack_dir, summary_for_stack


def check_upstream_pstack(stack_dir: Path, skip_fetch: bool = False) -> dict:
    upstream = stack_dir / "upstream-pstack"
    result = {"ok": False, "state": "unknown", "commits": [], "files": []}
    if not (upstream / ".git").exists():
        return dict(result, error="Upstream checkout missing.")

    def git(*args):
        p = subprocess.run(["git", "-C", str(upstream), *args], capture_output=True,
                           text=True, timeout=15, errors="replace")
        if p.returncode:
            raise ValueError(f"git {args[0]} failed with exit {p.returncode}")
        return p.stdout.splitlines()

    if not skip_fetch:
        try:
            git("fetch", "--quiet", "origin")
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            return dict(result, state="fetch_failed", error=f"Fetch failed. Upstream status unknown. {exc}")
    try:
        delta = "HEAD..origin/main"
        commits = git("log", "--oneline", delta)
        files = git("diff", "--name-only", delta) if commits else []
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return dict(result, state="history_unavailable",
                    error=f"Cannot compare HEAD and origin/main. Check local history. {exc}")
    return dict(result, ok=True, state="cached" if skip_fetch else "fetched", commits=commits, files=files)


def render_markdown(upstream, doctor, tel):
    today = dt.datetime.now(dt.timezone.utc).date()
    status = "ALL CHECKS PASSED" if doctor["ok"] else "ISSUES FOUND"
    lines = [f"# estack weekly digest · {today}", "", "## Installation",
             f"**{status}** ({doctor['passed']}/{doctor['total']})"]
    lines.extend(f"- {label}" for label in doctor["failures"])
    lines.extend(["", "## Upstream pstack"])
    if not upstream["ok"]:
        lines.append(upstream["error"])
    else:
        if upstream["state"] == "cached":
            lines.append("Offline result using cached origin/main. Remote freshness unknown.")
        commits = upstream["commits"]
        if not commits:
            lines.append("Up to date against the compared ref. No new commits.")
        else:
            lines.append(f"{len(commits)} incoming commits. No changes applied.")
            lines.extend(f"- {c}" for c in commits[:15])
            lines.extend(f"- {f}" for f in upstream["files"][:12])
    c = tel["coverage"]
    lines.extend(["", "## Recorded activity over 30 days",
                  f"{tel['totalEvents']} recorded events. {c['completed']}/{c['attempts']} logged attempts completed.",
                  f"{c['passes']} passed, {c['fails']} failed, {c['cancelled']} cancelled, {c['unknown']} unknown.",
                  f"{tel['counts']['failover']} failovers and {tel['crossVendor']['review_catch']} cross-vendor review findings.",
                  "No assessment of unlogged work."])
    lines.extend(f"- {signal}" for signal in tel["signals"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stack_dir", type=Path, nargs="?", default=default_stack_dir())
    parser.add_argument("--skip-fetch", action="store_true", help="Compare cached Git history only")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = args.stack_dir.expanduser().resolve()
    upstream = check_upstream_pstack(root, args.skip_fetch)
    doctor = check_install(root)
    telemetry = summary_for_stack(root)
    if args.json:
        print(json.dumps(dict(upstream=upstream, doctor=doctor, telemetry=telemetry), indent=2))
    else:
        print(render_markdown(upstream, doctor, telemetry))


if __name__ == "__main__":
    main()
