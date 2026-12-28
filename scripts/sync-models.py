#!/usr/bin/env python3
"""Generate pstack-models.md and ACTIVE-ROLES.md from models.json.

Single source of truth for estack: update models.json (manually or via the
`model-refresh` skill), run this script, and every harness picks up the new
frontier winners and effort tiers with zero manual multi-file editing.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def fmt_alias(entry: dict, level_key: str = "defaultEffort") -> str:
    alias = entry.get("alias") or entry["model"]
    effort = entry.get(level_key) or entry["defaultEffort"]
    return f"{alias} {effort}"


def fmt_target(entry: dict, level_key: str = "defaultEffort") -> str:
    effort = entry.get(level_key) or entry["defaultEffort"]
    cap = entry.get("contextSoftCapTokens")
    cap_str = f", `<{cap // 1000}K` ctx" if cap else ""
    return f"`{entry['provider']}` / `{entry['model']}` (`{entry['optionKey']}: \"{effort}\"`{cap_str})"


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
    required = ["lead_systems", "systems_wingman", "ui_visual", "review_audit"]
    for r in required:
        if r not in roles or "primary" not in roles[r]:
            raise ValueError(f"models.json missing required role or primary entry: {r}")

    policy = cfg.get("policy") or {}
    if policy.get("requireCrossVendorReview", True):
        lead_vendor = roles["lead_systems"]["primary"].get("vendor")
        rev_vendor = roles["review_audit"]["primary"].get("vendor")
        if lead_vendor and rev_vendor and lead_vendor == rev_vendor:
            raise ValueError(
                f"Policy violation: lead_systems ({lead_vendor}) and review_audit ({rev_vendor}) "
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
    lead = roles["lead_systems"]["primary"]
    wingman = roles["systems_wingman"]["primary"]
    ui = roles["ui_visual"]["primary"]
    review = roles["review_audit"]["primary"]

    arena_runners = dedupe_preserve([
        fmt_alias(lead, "defaultEffort"),
        fmt_alias(wingman, "defaultEffort"),
        fmt_alias(ui, "hardEffort"),
    ])
    cross_judges = dedupe_preserve([
        fmt_alias(review, "defaultEffort"),
        fmt_alias(wingman, "hardEffort"),
        fmt_alias(lead, "hardEffort"),
    ])

    lines = [
        "# AUTO-GENERATED from models.json by scripts/sync-models.py — do not hand-edit.",
        f"# Last evaluated: {cfg.get('lastEvaluated', 'unknown')}",
        "# `inherit-parent` or `auto` as a value: the role runs on the parent chat model.",
        "# A value `<model> <effort>`, such as `opus medium`, works natively in Claude Code's `Agent` tool.",
        "# Inside T3 Code, read ~/.agent-stack/t3-pstack-adapter.md and ~/.agent-stack/ACTIVE-ROLES.md: cross-vendor roles MUST run via `delegate_task`.",
        "# defaults: 3",
        "# budget: medium (high)",
        f"feature, refactoring: {fmt_alias(lead, 'defaultEffort')}",
        f"bug-fix: {fmt_alias(lead, 'hardEffort')}",
        f"perf-issue: {fmt_alias(lead, 'hardEffort')}",
        f"hillclimb: {fmt_alias(lead, 'hardEffort')}",
        f"judgment and prose: {fmt_alias(lead, 'defaultEffort')}",
        f"arena runners: {', '.join(arena_runners)}",
        f"arena cross-judge pool: {', '.join(cross_judges)}",
        f"swarm workers: {fmt_alias(wingman, 'defaultEffort')}",
        f"interrogate reviewers: {fmt_alias(review, 'defaultEffort')}",
        "",
    ]
    return "\n".join(lines)


def render_active_roles(cfg: dict) -> str:
    roles = cfg["roles"]
    lead = roles["lead_systems"]
    wingman = roles["systems_wingman"]
    ui = roles["ui_visual"]
    review = roles["review_audit"]
    second_adv = review.get("highRiskSecondAdversary")

    lines = [
        "# Active Model Roster (`ACTIVE-ROLES.md`)",
        "",
        f"> **Auto-generated from `models.json`** (last evaluated: `{cfg.get('lastEvaluated', 'unknown')}`). "
        "Run the `model-refresh` skill whenever new frontier models release, then regenerate via `scripts/sync-models.py`.",
        "",
        "## Current Role Winners (Default Effort → Hard / Escalate)",
        "",
        "| Role | Primary Target (Default) | Hard / Complex | Escalate Only | Benchmark Basis |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]

    for key in ("lead_systems", "systems_wingman", "ui_visual", "review_audit"):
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
    for key in ("lead_systems", "systems_wingman", "ui_visual", "review_audit"):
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
        lines.append(
            f"| `{e.get('alias') or e['model']}` | `{e['provider']}` | `{e['model']}` | `{e['optionKey']}` |"
        )

    lines.extend([
        "",
        "## Ordered Fallback Ladders (Authorized on Quota / Unavailability)",
        "",
        "Always filter through `orchestrator_capabilities` (`canRunChildTask: true`) and announce a fallback in one line.",
        "",
    ])

    for key in ("lead_systems", "systems_wingman", "ui_visual", "review_audit"):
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
        "## Cross-Vendor Review & Unstick Rules",
        "",
        "- **Never self-review**: If the active author belongs to the same vendor as `review_audit.primary`, step down `review_audit.fallbacks` to the first available entry from a **different vendor**.",
        f"- **Unstick rule**: After **{cfg.get('policy', {}).get('unstickAfterFailedAttempts', 2)} failed fix attempts** on the same bug/gate, bounce a fresh root-cause hunt to `systems_wingman` (or `review_audit` if `systems_wingman` is leading) at `hardEffort` before escalating the same model to `xhigh`/`max`.",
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
