"""Validation and rendering shared by sync, doctor and routing."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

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
        if roles["backend_systems"]["primary"].get("vendor") == roles["review_audit"]["primary"].get("vendor"):
            raise ValueError("backend_systems and review_audit must use different vendors.")
    vendors = {}
    options = {"codex": "reasoningEffort", "antigravity": "thought_level", "claudeAgent": "effort"}
    for name in ROLE_ORDER:
        role = roles[name]
        if not isinstance(role.get("fallbacks", []), list) or not role.get("label"):
            raise ValueError(f"Malformed role: {name}")
        targets = set()
        for i, entry in enumerate([role["primary"], *role.get("fallbacks", [])]):
            if not isinstance(entry, dict) or any(not isinstance(entry.get(k), str) or not entry[k].strip()
                                                  for k in ("provider", "model", "vendor")):
                raise ValueError(f"Missing provider/model/vendor for {name} entry {i}")
            provider, model = entry["provider"], entry["model"]
            alias = entry.get("alias") or ""
            if policy.get("neverDefaultClaudeSonnet", True) and entry.get("vendor") == "anthropic":
                if "sonnet" in model.lower() or "sonnet" in alias.lower():
                    raise ValueError(f"Policy violation: {name} cannot use Claude Sonnet ({provider}/{model}); always use Opus.")
            target = (provider, model)
            if target in targets:
                raise ValueError(f"Duplicate {target} in {name}")
            targets.add(target)
            if entry.get("vendor") != vendors.setdefault(model, entry["vendor"]):
                raise ValueError(f"Inconsistent vendor for {model}")
            key = entry.get("optionKey")
            if "optionKey" not in entry or (key is not None and key != options.get(provider)):
                raise ValueError(f"Invalid option key for {provider}/{model}")
            cap = entry.get("contextSoftCapTokens", 1)
            if type(cap) is not int or cap <= 0:
                raise ValueError(f"Invalid context cap for {model}")
            allowed = {"low", "medium", "high", "xhigh", "max", "ultra"} if key else {"default"}
            if provider == "antigravity" and key:
                allowed -= {"max", "ultra"}
                if model in ("gemini-4-carbon", "claude-opus-5-5"):
                    allowed.discard("xhigh")
            if provider == "claudeAgent":
                allowed.discard("ultra")
            for field in ("defaultEffort", "hardEffort", "escalateEffort"):
                if field == "escalateEffort" and field not in entry:
                    continue
                value = entry.get(field)
                if field != "escalateEffort" and value in ("max", "ultra") and policy.get("neverDefaultMaxEffort", True):
                    raise ValueError(f"Policy violation: {name}.{field} cannot default to '{value}'.")
                if value not in allowed:
                    raise ValueError(f"Invalid {field} for {provider}/{model}")
    review = roles["review_audit"]
    if "highRiskSecondAdversary" in review or review.get("highRiskReviewers") != 2:
        raise ValueError("Use highRiskReviewers: 2 instead of a fixed second adversary.")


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
        "## Ordered fallback candidates",
        "",
        "Filter by user permission, model availability and prior attempts. Announce any fallback.",
        "",
    ])

    for key in ROLE_ORDER:
        r = roles[key]
        chain = [r["primary"]] + (r.get("fallbacks") or [])
        chain_str = " → ".join(
            f"`{c['provider']}/{c['model']}` (`{c['defaultEffort']}`)" for c in chain
        )
        lines.append(f"- **`{key}`**: {chain_str}")

    lines.extend([
        "",
        "## Choosing reviewers and retrying a worker",
        "",
        "Use scripts/route.py with permitted providers and the actual author. For high-risk work request two distinct reviewer vendors with --high-risk. Report unavailable seats or a same-vendor second pass explicitly.",
        "",
        "## Handoff and recovery",
        "",
        f"- Save progress in `{checkpoint}` after each phase. Confirm that the project ignores this file.",
        f"- After {policy.get('unstickAfterFailedAttempts', 2)} failed fixes, try an allowed different vendor. If none is available, state the restriction and recheck the original assumption.",
        "",
    ])
    return "\n".join(lines)


def render_files(cfg):
    validate_config(cfg)
    return {"pstack-models.md": render_pstack_models(cfg), "ACTIVE-ROLES.md": render_active_roles(cfg)}


def sync(root: Path):
    rendered = render_files(json.loads((root / "models.json").read_text(encoding="utf-8")))
    with TemporaryDirectory(dir=root) as folder:
        staging = Path(folder)
        for name, text in rendered.items():
            (staging / name).write_bytes(text.encode("utf-8"))
            dest = root / name
            if dest.exists():
                (staging / (name + ".old")).write_bytes(dest.read_bytes())
        replaced = []
        try:
            for name in rendered:
                os.replace(staging / name, root / name)
                replaced.append(name)
        except OSError:
            for name in reversed(replaced):
                old = staging / (name + ".old")
                if old.exists():
                    os.replace(old, root / name)
                else:
                    (root / name).unlink()
            raise
