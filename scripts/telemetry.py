#!/usr/bin/env python3
"""Lightweight local telemetry & model scorecard ledger for estack.

Logs append-only JSONL events to ~/.agent-stack/telemetry.jsonl (gitignored):
  - failover      : worker hit quota/rate-limit and failed over to fallback
  - review_catch  : cross-vendor reviewer caught a real bug in authored code
  - unstick       : cross-vendor unstick debugger broke a failed-attempt loop
  - arena_win     : winning model in a head-to-head /arena bakeoff
  - task_complete : completed delegated slice with pass/fail outcome

Used by `scripts/render-status.py` (Scorecard tab) and `model-refresh`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

VALID_TYPES = ("failover", "review_catch", "unstick", "arena_win", "task_complete")


def default_ledger_path() -> Path:
    env_path = os.environ.get("ESTACK_TELEMETRY_FILE")
    if env_path:
        return Path(env_path).expanduser().resolve()
    stack_dir = Path(os.environ.get("AGENT_STACK_DIR") or (Path.home() / ".agent-stack")).expanduser().resolve()
    return stack_dir / "telemetry.jsonl"


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(ts: str) -> Optional[dt.datetime]:
    if not ts:
        return None
    try:
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"
        return dt.datetime.fromisoformat(ts)
    except ValueError:
        return None


def load_events(ledger: Path, days: int = 0) -> list[dict[str, Any]]:
    if not ledger.is_file():
        return []
    cutoff: Optional[dt.datetime] = None
    if days > 0:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    out: list[dict[str, Any]] = []
    for line in ledger.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        if cutoff is not None:
            parsed = parse_iso(str(ev.get("ts", "")))
            if parsed is not None and parsed < cutoff:
                continue
        out.append(ev)
    return out


def summarize_events(events: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {t: 0 for t in VALID_TYPES}
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    models: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "model": "",
            "tasks": 0,
            "passes": 0,
            "fails": 0,
            "failoversOut": 0,
            "failoversIn": 0,
            "bugsCaught": 0,
            "bugsAuthored": 0,
            "unstickWins": 0,
            "unstickNeeded": 0,
            "arenaWins": 0,
        }
    )

    def ensure_model(name: str) -> dict[str, Any]:
        key = name.strip()
        m = models[key]
        m["model"] = key
        return m

    for ev in events:
        etype = ev.get("type")
        if etype in counts:
            counts[etype] += 1

        if etype == "failover":
            fm = str(ev.get("from_model") or "").strip()
            tm = str(ev.get("to_model") or "").strip()
            if fm:
                ensure_model(fm)["failoversOut"] += 1
            if tm:
                ensure_model(tm)["failoversIn"] += 1

        elif etype == "review_catch":
            auth = str(ev.get("author") or "").strip()
            rev = str(ev.get("reviewer") or "").strip()
            sev = str(ev.get("severity") or "medium").lower()
            if sev in severity_counts:
                severity_counts[sev] += 1
            if auth:
                ensure_model(auth)["bugsAuthored"] += 1
            if rev:
                ensure_model(rev)["bugsCaught"] += 1

        elif etype == "unstick":
            stuck = str(ev.get("from_model") or "").strip()
            helper = str(ev.get("to_model") or "").strip()
            if stuck:
                ensure_model(stuck)["unstickNeeded"] += 1
            if helper:
                ensure_model(helper)["unstickWins"] += 1

        elif etype == "arena_win":
            winner = str(ev.get("model") or "").strip()
            if winner:
                ensure_model(winner)["arenaWins"] += 1

        elif etype == "task_complete":
            mod = str(ev.get("model") or "").strip()
            outcome = str(ev.get("outcome") or "pass").lower()
            if mod:
                m = ensure_model(mod)
                m["tasks"] += 1
                if outcome == "pass":
                    m["passes"] += 1
                else:
                    m["fails"] += 1

    model_rows = []
    for row in models.values():
        t = row["tasks"]
        row["passRate"] = round((row["passes"] / t) * 100) if t > 0 else None
        # Composite activity score for sorting
        activity = (
            row["tasks"] * 2
            + row["bugsCaught"] * 3
            + row["arenaWins"] * 4
            + row["unstickWins"] * 3
            + row["failoversIn"]
            + row["failoversOut"]
        )
        row["_activity"] = activity
        model_rows.append(row)

    model_rows.sort(key=lambda r: (-r["_activity"], r["model"]))
    for r in model_rows:
        r.pop("_activity", None)

    signals: list[str] = []
    for r in model_rows:
        if r["failoversOut"] >= 3:
            signals.append(
                f"{r['model']} hit {r['failoversOut']} quota/availability failovers; consider checking limits or fallback priority in model-refresh."
            )
        if r["bugsCaught"] >= 2:
            signals.append(
                f"{r['model']} caught {r['bugsCaught']} cross-vendor review bugs, confirming review diversity value."
            )
        if r["unstickWins"] >= 2:
            signals.append(
                f"{r['model']} resolved {r['unstickWins']} cross-vendor unstick bounces."
            )

    return {
        "totalEvents": len(events),
        "counts": counts,
        "severity": severity_counts,
        "models": model_rows,
        "signals": signals,
        "recent": list(reversed(events[-12:])),
    }


def cmd_record(args: argparse.Namespace) -> int:
    ledger = Path(args.ledger).expanduser().resolve() if args.ledger else default_ledger_path()
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ev: dict[str, Any] = {
        "ts": utc_now_iso(),
        "type": args.event_type,
    }
    optional_fields = {
        "role": args.role,
        "model": args.model,
        "from_model": args.from_model,
        "to_model": args.to_model,
        "author": args.author,
        "reviewer": args.reviewer,
        "severity": args.severity,
        "category": args.category,
        "runners": args.runners,
        "outcome": args.outcome,
        "reason": args.reason,
        "repo": args.repo,
        "note": args.note,
    }
    for k, v in optional_fields.items():
        if v is not None and str(v).strip() != "":
            ev[k] = str(v).strip()

    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ev, separators=(",", ":")) + "\n")
    print(f"Recorded {args.event_type} event in {ledger}")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    ledger = Path(args.ledger).expanduser().resolve() if args.ledger else default_ledger_path()
    events = load_events(ledger, days=args.days)
    summary = summarize_events(events)
    if args.json:
        print(json.dumps(summary, indent=2))
        return 0

    print(f"estack telemetry summary ({summary['totalEvents']} events, ledger: {ledger})")
    c = summary["counts"]
    print(
        f"  tasks={c['task_complete']} | failovers={c['failover']} | "
        f"review_catches={c['review_catch']} | unsticks={c['unstick']} | arena_wins={c['arena_win']}"
    )
    if summary["models"]:
        print("\nPer-model scorecard:")
        for r in summary["models"]:
            pr = f"{r['passRate']}%" if r["passRate"] is not None else "-"
            print(
                f"  - {r['model']:32} tasks={r['tasks']} (pass {pr}) "
                f"failover_out={r['failoversOut']} caught={r['bugsCaught']} "
                f"unstick_wins={r['unstickWins']} arena_wins={r['arenaWins']}"
            )
    if summary["signals"]:
        print("\nSignals for model-refresh:")
        for s in summary["signals"]:
            print(f"  * {s}")
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    ledger = Path(args.ledger).expanduser().resolve() if args.ledger else default_ledger_path()
    if ledger.is_file():
        ledger.unlink()
        print(f"Cleared telemetry ledger: {ledger}")
    else:
        print(f"No telemetry ledger found at {ledger}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="estack local model scorecard & failover ledger")
    parser.add_argument("--ledger", default="", help="Override telemetry.jsonl path")
    sub = parser.add_subparsers(dest="command", required=True)

    p_rec = sub.add_parser("record", help="Record a telemetry event")
    p_rec.add_argument("event_type", choices=VALID_TYPES)
    p_rec.add_argument("--role", default="")
    p_rec.add_argument("--model", default="")
    p_rec.add_argument("--from-model", dest="from_model", default="")
    p_rec.add_argument("--to-model", dest="to_model", default="")
    p_rec.add_argument("--author", default="")
    p_rec.add_argument("--reviewer", default="")
    p_rec.add_argument("--severity", choices=("critical", "high", "medium", "low"), default=None)
    p_rec.add_argument("--category", default="")
    p_rec.add_argument("--runners", default="")
    p_rec.add_argument("--outcome", choices=("pass", "fail"), default=None)
    p_rec.add_argument("--reason", default="")
    p_rec.add_argument("--repo", default="")
    p_rec.add_argument("--note", default="")
    p_rec.set_defaults(func=cmd_record)

    p_sum = sub.add_parser("summary", help="Summarize scorecard metrics")
    p_sum.add_argument("--json", action="store_true", help="Output JSON")
    p_sum.add_argument("--days", type=int, default=30, help="Window in days (0 = all time)")
    p_sum.set_defaults(func=cmd_summary)

    p_rst = sub.add_parser("reset", help="Clear telemetry ledger")
    p_rst.set_defaults(func=cmd_reset)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
