#!/usr/bin/env python3
"""Append-only local JSONL ledger and model scorecard for estack.

Each (task_id, attempt_id) has one completion. Other event types can accompany
that attempt. Coverage describes logged attempts only, not unlogged work.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

VALID_TYPES = ("failover", "review_catch", "unstick", "arena_win", "task_complete")
OUTCOMES = ("pass", "fail", "cancelled")
VERIFICATIONS = ("pass", "fail", "skipped")
Event = dict[str, Any]
PAIR_FIELDS = {
    "failover": ("from_model", "to_model", "failoversOut", "failoversIn"),
    "review_catch": ("author", "reviewer", "bugsAuthored", "bugsCaught"),
    "unstick": ("from_model", "to_model", "unstickNeeded", "unstickWins"),
}
CROSS_VENDOR_METRICS = {"review_catch": "crossVendorCatches", "unstick": "crossVendorUnsticks"}


def default_stack_dir() -> Path:
    return Path(os.environ.get("AGENT_STACK_DIR") or (Path.home() / ".agent-stack")).expanduser().resolve()


def default_ledger_path(stack_dir: Optional[Path] = None) -> Path:
    env_path = os.environ.get("ESTACK_TELEMETRY_FILE")
    if env_path:
        return Path(env_path).expanduser().resolve()
    return (stack_dir or default_stack_dir()) / "telemetry.jsonl"


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(ts: str) -> Optional[dt.datetime]:
    if not ts:
        return None
    try:
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"
        parsed = dt.datetime.fromisoformat(ts)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def load_events(ledger: Path, days: int = 0) -> list[Event]:
    if not ledger.is_file():
        return []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days) if days > 0 else None
    out = []
    for line in ledger.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict) or ev.get("type") not in VALID_TYPES:
            continue
        if cutoff is not None:
            parsed = parse_iso(str(ev.get("ts", "")))
            if parsed is not None and parsed < cutoff:
                continue
        out.append(ev)
    return out


def field(row: Event, name: str) -> str:
    value = row.get(name)
    return value.strip() if isinstance(value, str) else ""


def vendor_index(stack_dir: Path) -> dict[str, str]:
    """Keep only unambiguous names, including provider-qualified aliases."""
    try:
        config = json.loads((stack_dir / "models.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    roles = config.get("roles") if isinstance(config, dict) else None
    if not isinstance(roles, dict):
        return {}
    vendors: dict[str, set[str]] = defaultdict(set)
    for role in roles.values():
        if not isinstance(role, dict):
            continue
        for value in role.values():
            for entry in value if isinstance(value, list) else [value]:
                if not isinstance(entry, dict):
                    continue
                provider, model, vendor = (field(entry, k) for k in ("provider", "model", "vendor"))
                if not provider or not model or not vendor:
                    continue
                for name in {model, field(entry, "alias")} - {""}:
                    vendors[f"{provider}/{name}"].add(vendor.casefold())
                    vendors[name].add(vendor.casefold())
    return {name: next(iter(matches)) for name, matches in vendors.items() if len(matches) == 1}


def attempt_key(event: Event) -> Optional[tuple[str, str]]:
    task, attempt = field(event, "task_id"), field(event, "attempt_id")
    return (task, attempt) if task and attempt else None


def unique_events(events: list[Event]) -> tuple[list[Event], int]:
    """Ignore replays, preserving distinct findings and retries in the append-only log."""
    unique = []
    completions: dict[tuple[str, str], int] = {}
    conflicts = set()
    seen = set()
    for event in events:
        key = attempt_key(event)
        if key and event.get("type") == "task_complete":
            if key in completions:
                index = completions[key]
                previous = unique[index]
                if any(field(previous, k) != field(event, k) for k in ("model", "outcome", "verification")):
                    conflicts.add(key)
                    model = field(previous, "model") if field(previous, "model") == field(event, "model") else ""
                    unique[index] = dict(previous, model=model, outcome="unknown", verification="unknown")
                continue
            completions[key] = len(unique)
        elif key:
            signature = json.dumps({k: v for k, v in event.items() if k != "ts"}, sort_keys=True)
            if signature in seen:
                continue
            seen.add(signature)
        unique.append(event)
    return unique, len(conflicts)


def result_counts() -> dict[str, int]:
    return dict(passes=0, fails=0, cancelled=0, unknown=0, verified=0, skipped=0)


def completion_result(event: Event) -> str:
    outcome, verification = field(event, "outcome"), field(event, "verification")
    if not attempt_key(event) or not field(event, "model"):
        return "unknown"
    if outcome not in OUTCOMES or verification not in VERIFICATIONS:
        return "unknown"
    if outcome == "cancelled":
        return "cancelled"
    if outcome == "fail" or verification == "fail":
        return "fail"
    return "pass" if verification == "pass" else "unknown"


def summarize_events(events: list[Event], vendors: Optional[dict[str, str]] = None) -> dict[str, Any]:
    if vendors is None:
        vendors = vendor_index(default_stack_dir())
    unique, conflicts = unique_events(events)
    counts = {t: 0 for t in VALID_TYPES}
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "unknown": 0}
    diversity = {
        key: dict.fromkeys(CROSS_VENDOR_METRICS, 0)
        for key in ("crossVendor", "sameVendor", "unknownVendor")
    }
    coverage = dict(
        result_counts(), completed=0, missingIds=0,
        duplicates=len(events) - len(unique), conflicts=conflicts,
    )
    attempts = set()
    models: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            **result_counts(),
            "tasks": 0,
            "failoversOut": 0,
            "failoversIn": 0,
            "bugsCaught": 0,
            "bugsAuthored": 0,
            "crossVendorCatches": 0,
            "unstickWins": 0,
            "unstickNeeded": 0,
            "crossVendorUnsticks": 0,
            "arenaWins": 0,
        }
    )

    for ev in unique:
        etype = field(ev, "type")
        if etype not in counts:
            continue
        counts[etype] += 1
        key = attempt_key(ev)
        if key:
            attempts.add(key)
        else:
            coverage["missingIds"] += 1

        if etype in PAIR_FIELDS:
            source_key, target_key, out_count, in_count = PAIR_FIELDS[etype]
            source, target = field(ev, source_key), field(ev, target_key)
            if source:
                models[source][out_count] += 1
            if target:
                models[target][in_count] += 1
            if etype == "review_catch":
                severity = field(ev, "severity").lower()
                severity_counts[severity if severity in severity_counts else "unknown"] += 1
            if etype not in CROSS_VENDOR_METRICS:
                continue
            first, second = vendors.get(source), vendors.get(target)
            if not key or not first or not second:
                diversity["unknownVendor"][etype] += 1
            elif first == second:
                diversity["sameVendor"][etype] += 1
            else:
                diversity["crossVendor"][etype] += 1
                models[target][CROSS_VENDOR_METRICS[etype]] += 1

        elif etype == "arena_win":
            winner = field(ev, "model")
            if winner:
                models[winner]["arenaWins"] += 1

        elif etype == "task_complete":
            if key:
                coverage["completed"] += 1
            model = field(ev, "model")
            result = completion_result(ev)
            metric = {"pass": "passes", "fail": "fails"}.get(result, result)
            verification = field(ev, "verification")
            counters = [coverage]
            if model:
                models[model]["tasks"] += 1
                counters.append(models[model])
            for counter in counters:
                counter[metric] += 1
                if key and verification in VERIFICATIONS:
                    counter["skipped" if verification == "skipped" else "verified"] += 1

    coverage["attempts"] = len(attempts)
    model_rows = []
    for name, row in sorted(models.items()):
        row["model"] = name
        scored = row["passes"] + row["fails"]
        row["passRate"] = round(row["passes"] * 100 / scored) if scored else None
        model_rows.append(row)

    return {
        "totalEvents": len(unique),
        "counts": counts,
        "coverage": coverage,
        **diversity,
        "severity": severity_counts,
        "models": model_rows,
        "signals": [],
        "recent": [dict(ev, result=completion_result(ev)) if ev.get("type") == "task_complete" else ev
                   for ev in reversed(unique[-12:])],
    }


def summary_for_stack(stack_dir: Path, days: int = 30, *, ledger: Optional[Path] = None) -> dict[str, Any]:
    """Read the selected stack's registry even when the ledger is stored elsewhere."""
    events = load_events(ledger or default_ledger_path(stack_dir), days=days)
    return summarize_events(events, vendor_index(stack_dir))


def cmd_record(args: argparse.Namespace) -> int:
    ledger = args.ledger
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ev: dict[str, Any] = {
        "ts": utc_now_iso(),
        "type": args.event_type,
        "task_id": args.task_id,
        "attempt_id": args.attempt_id,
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
        "verification": args.verification,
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
    ledger = args.ledger
    summary = summary_for_stack(default_stack_dir(), args.days, ledger=ledger)
    if args.json:
        print(json.dumps(summary, indent=2))
        return 0

    print(f"estack telemetry summary ({summary['totalEvents']} events, ledger: {ledger})")
    c = summary["counts"]
    print(
        f"  completion events={c['task_complete']} | failovers={c['failover']} | "
        f"review_catches={c['review_catch']} | unsticks={c['unstick']} | arena_wins={c['arena_win']}"
    )
    coverage = summary["coverage"]
    print(
        f"  logged attempts={coverage['attempts']} | completed={coverage['completed']} | "
        f"missing IDs={coverage['missingIds']} | duplicates={coverage['duplicates']} | conflicts={coverage['conflicts']}"
    )
    print(
        f"  passes={coverage['passes']} | fails={coverage['fails']} | cancelled={coverage['cancelled']} | "
        f"unknown={coverage['unknown']} | checks run={coverage['verified']} | skipped={coverage['skipped']}"
    )
    for label in ("crossVendor", "sameVendor", "unknownVendor"):
        print(f"  {label} review_catches={summary[label]['review_catch']} | unsticks={summary[label]['unstick']}")
    if summary["models"]:
        print("\nPer-model scorecard:")
        for r in summary["models"]:
            pr = f"{r['passRate']}%" if r["passRate"] is not None else "-"
            print(
                f"  - {r['model']:32} attempts={r['tasks']} (pass {pr} of {r['passes'] + r['fails']} scored) "
                f"failover_out={r['failoversOut']} caught={r['bugsCaught']} "
                f"unstick_wins={r['unstickWins']} arena_wins={r['arenaWins']}"
            )
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    ledger = args.ledger
    if ledger.is_file():
        ledger.unlink()
        print(f"Cleared telemetry ledger: {ledger}")
    else:
        print(f"No telemetry ledger found at {ledger}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="estack local model scorecard & failover ledger")
    parser.add_argument("--ledger", type=Path, help="Override telemetry.jsonl path")
    sub = parser.add_subparsers(dest="command", required=True)

    p_rec = sub.add_parser("record", help="Record a telemetry event")
    p_rec.add_argument("event_type", choices=VALID_TYPES)
    p_rec.add_argument("--task-id", type=str.strip, required=True)
    p_rec.add_argument("--attempt-id", type=str.strip, required=True)
    p_rec.add_argument("--role", default="")
    p_rec.add_argument("--model", default="")
    p_rec.add_argument("--from-model", dest="from_model", default="")
    p_rec.add_argument("--to-model", dest="to_model", default="")
    p_rec.add_argument("--author", default="")
    p_rec.add_argument("--reviewer", default="")
    p_rec.add_argument("--severity", choices=("critical", "high", "medium", "low"), default=None)
    p_rec.add_argument("--category", default="")
    p_rec.add_argument("--runners", default="")
    p_rec.add_argument("--outcome", choices=OUTCOMES, help="Required for task_complete")
    p_rec.add_argument("--verification", choices=VERIFICATIONS, help="Required for task_complete")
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
    args.ledger = args.ledger.expanduser().resolve() if args.ledger else default_ledger_path()
    if args.command == "record":
        if not args.task_id or not args.attempt_id:
            p_rec.error("--task-id and --attempt-id must be nonempty")
        if args.event_type in ("task_complete", "arena_win") and not args.model.strip():
            p_rec.error("provide --model")
        if args.event_type in ("unstick", "failover") and not (args.from_model.strip() and args.to_model.strip()):
            p_rec.error("provide --from-model and --to-model")
        if args.event_type == "review_catch" and not (args.author.strip() and args.reviewer.strip()):
            p_rec.error("provide --author and --reviewer")
        if args.event_type == "task_complete" and not (args.outcome and args.verification):
            p_rec.error("task_complete requires --outcome and --verification")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
