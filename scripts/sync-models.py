#!/usr/bin/env python3
"""Generate pstack-models.md and ACTIVE-ROLES.md from models.json (v2).

Single source of truth for estack: update models.json (manually or via
`model-refresh`), run this script, and every harness picks up the new
frontier winners, effort tiers, and control-plane/worker-plane split atomically.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROLE_ORDER = ("orchestrator", "backend_systems", "systems_wingman", "ui_visual", "review_audit")


def fmt_alias(entry: dict, level_key: str = "defaultEffort") -> str:
    alias = entry.get("alias") or entry["model"]
    effort = entry.get(level_key) or entry["defaultEffort"]
    return f"{alias} {effort}"


def fmt_target(entry: dict, level_key: str = "defaultEffort") -> str:
    effort = entry.get(level_key) or entry["defaultEffort"]
    cap = entry.get("contextSoftCapTokens")
    cap_str = f", `<{cap // 1000}K` ctx" if cap else ""
    opt_key = entry.get("optionKey")
    if opt_key:
        return f"`{entry['provider']}` / `{entry['model']}` (`{opt_key}: \"{effort}\"`{cap_str})"
    return f"`{entry['provider']}` / `{entry['model']}`" + (f" (`<{cap // 1000}K` ctx)" if cap else "")


def dedupe_preserve(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def validate_config(cfg: dict) -> None:
    roles = cfg.get("roles") or {}
    for r in ROLE_ORDER:
        if r not in roles or "primary" not in roles[r]:
            raise ValueError(f"models.json missing required role or primary entry: {r}")

    policy = cfg.get("policy") or {}
    if policy.get("requireCrossVendorReview", True):
        backend_vendor = roles["backend_systems"]["primary"].get("vendor")
        rev_vendor = roles["review_audit"]["primary"].get("vendor")
        if backend_vendor and rev_vendor and backend_vendor == rev_vendor:
            raise ValueError(
                f"Policy violation: backend_systems ({backend_vendor}) and review_audit ({rev_vendor}) "
                "must use different vendors for independent cross-model review."
            )

    if policy.get("neverDefaultMaxEffort", True):
        for rname, rdata in roles.items():
            for field in ("defaultEffort", "hardEffort"):
                val = rdata["primary"].get(field)
                if val in ("max", "ultra"):
                    raise ValueError(
                        f"Policy violation: {rname}.primary.{field} cannot default to '{val}'."
                    )


def render_pstack_models(cfg: dict) -> str:
    roles = cfg["roles"]
    orch = roles["orchestrator"]["primary"]
    backend = roles["backend_systems"]["primary"]
    wingman = roles["systems_wingman"]["primary"]
    ui = roles["ui_visual"]["primary"]
    review = roles["review_audit"]["primary"]

    arena_runners = dedupe_preserve([
        fmt_alias(backend, "defaultEffort"),
        fmt_alias(wingman, "defaultEffort"),
        fmt_alias(ui, "hardEffort"),
    ])
    cross_judges = dedupe_preserve([
        fmt_alias(review, "defaultEffort"),
        fmt_alias(wingman, "hardEffort"),
        fmt_alias(backend, "hardEffort"),
    ])

    lines = [
        "# AUTO-GENERATED from models.json by scripts/sync-models.py — do not hand-edit.",
        f"# Last evaluated: {cfg.get('lastEvaluated', 'unknown')}",
        "# `inherit-parent` or `auto` as a value: the role runs on the parent chat model.",
        "# A value `<model> <effort>`, such as `opus medium`, works natively in Claude Code's `Agent` tool.",
        "# Inside T3 Code, read ~/.agent-stack/t3-pstack-adapter.md and ~/.agent-stack/ACTIVE-ROLES.md: cross-vendor roles MUST run via `delegate_task`.",
        "# defaults: 3",
        "# budget: medium (high)",
        f"feature, refactoring: {fmt_alias(backend, 'defaultEffort')}",
        f"bug-fix: {fmt_alias(backend, 'hardEffort')}",
        f"perf-issue: {fmt_alias(backend, 'hardEffort')}",
        f"hillclimb: {fmt_alias(backend, 'hardEffort')}",
        f"judgment and prose: {fmt_alias(orch, 'defaultEffort')}",
        f"arena runners: {', '.join(arena_runners)}",
        f"arena cross-judge pool: {', '.join(cross_judges)}",
        f"swarm workers: {fmt_alias(wingman, 'defaultEffort')}",
        f"interrogate reviewers: {fmt_alias(review, 'defaultEffort')}",
        "",
    ]
    return "\n".join(lines)


def render_active_roles(cfg: dict) -> str:
    roles = cfg["roles"]
    review = roles["review_audit"]
    second_adv = review.get("highRiskSecondAdversary")
    policy = cfg.get("policy") or {}
    checkpoint = policy.get("checkpointFile", ".agents/handoff.md")

    lines = [
        "# Active Model Roster (`ACTIVE-ROLES.md`)",
        "",
        f"> **Auto-generated from `models.json`** (last evaluated: `{cfg.get('lastEvaluated', 'unknown')}`). "
        "Run the `model-refresh` skill whenever new frontier models release, then regenerate via `scripts/sync-models.py`.",
        "",
        "## Control Plane vs. Worker Plane (Default Effort → Hard / Escalate)",
        "",
        "| Role | Primary Target (Default) | Hard / Complex | Escalate Only | Benchmark / Rationale |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]

    for key in ROLE_ORDER:
        r = roles[key]
        p = r["primary"]
        esc = f"`{p['escalateEffort']}`" if p.get("escalateEffort") else "—"
        lines.append(
            f"| **`{key}`** ({r['label']}) | {fmt_target(p, 'defaultEffort')} | "
            f"`{p['hardEffort']}` | {esc} | {p.get('notes', '')} |"
        )

    lines.extend([
        "",
        "## T3 `delegate_task` Exact Target Map",
        "",
        "| Alias in `pstack-models.md` | Provider (`providerInstanceId`) | Model ID | Option Key |",
        "| :--- | :--- | :--- | :--- |",
    ])

    seen_models = set()
    all_entries = []
    for key in ROLE_ORDER:
        r = roles[key]
        all_entries.append(r["primary"])
        if r.get("highRiskSecondAdversary"):
            all_entries.append(r["highRiskSecondAdversary"])
        all_entries.extend(r.get("fallbacks") or [])

    for e in all_entries:
        ident = (e["provider"], e["model"])
        if ident in seen_models:
            continue
        seen_models.add(ident)
        opt_disp = f"`{e['optionKey']}`" if e.get("optionKey") else "*(none)*"
        lines.append(
            f"| `{e.get('alias') or e['model']}` | `{e['provider']}` | `{e['model']}` | {opt_disp} |"
        )

    lines.extend([
        "",
        "## Ordered Live Failover Ladders (Authorized on Quota / Unavailability)",
        "",
        "Always filter through `orchestrator_capabilities` (`canRunChildTask: true`) and announce a fallback in one line.",
        "",
    ])

    for key in ROLE_ORDER:
        r = roles[key]
        chain = [r["primary"]] + (r.get("fallbacks") or [])
        chain_str = " → ".join(
            f"`{c['provider']}/{c['model']}` (`{c['defaultEffort']}`)" for c in chain
        )
        lines.append(f"- **`{key}`**: {chain_str}")

    if second_adv:
        lines.extend([
            "",
            "## High-Risk 2nd Adversary (`interrogate`)",
            "",
            f"- For auth, billing, destructive migrations, concurrency, or netcode diffs, add {fmt_target(second_adv, 'defaultEffort')} in parallel with `review_audit`.",
        ])

    lines.extend([
        "",
        "## Fault-Tolerance, Review Diversity & Unstick Rules",
        "",
        f"- **Disk checkpoint (`{checkpoint}`)**: Orchestrator updates `{checkpoint}` (gitignored) after every completed phase and before pausing so any fresh thread can resume in 10 seconds.",
        "- **Never self-review**: If the worker that authored the code belongs to the same vendor as `review_audit.primary`, step down `review_audit.fallbacks` to the first available entry from a **different vendor**.",
        f"- **Unstick rule**: After **{policy.get('unstickAfterFailedAttempts', 2)} failed fix attempts** on the same bug/gate, bounce a fresh root-cause hunt to `systems_wingman` (or `review_audit` if `systems_wingman` is authoring) at `hardEffort` before escalating the same model to `xhigh`/`max`.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    stack_dir = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    models_path = stack_dir / "models.json"
    if not models_path.exists():
        print(f"ERROR: {models_path} not found", file=sys.stderr)
        return 1

    with models_path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)

    validate_config(cfg)

    pstack_out = stack_dir / "pstack-models.md"
    roles_out = stack_dir / "ACTIVE-ROLES.md"

    pstack_out.write_text(render_pstack_models(cfg), encoding="utf-8")
    roles_out.write_text(render_active_roles(cfg), encoding="utf-8")

    print(f"Generated {pstack_out}")
    print(f"Generated {roles_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
