# `estack` Evolution & Decision Log (`EVOLUTION.md`)

Tracks dated architectural upgrades, pruned rules, and trends evaluated via `model-refresh` and `stack-radar` so `estack` keeps improving without bloating or re-litigating old choices.

---

## 2026-12-28 — v2.0: Always-On Control Plane + Self-Evolving Radar

### Adopted
- **Control-Plane (`orchestrator`) vs. Worker-Plane (`backend_systems`, `systems_wingman`, `ui_visual`, `review_audit`) split**:
  - *Why*: Running a rate-limited flagship coder (`claude-opus-5-6` or `gpt-6.3-astra`) as the main thread caused live projects to stall when that provider hit its usage cap, and burned quota replaying 40-turn history.
  - *Solution*: Put high-headroom, 1M-context `antigravity/gemini-4-neon` (`medium`, or `Orchestrator (Neon)`) in the always-on `orchestrator` seat dispatching fresh scoped `delegate_task` bursts to Opus 5.6 / Codex 6.3 Astra / fresh Neon—enabling true live failover when any worker caps out.
- **Crash-proof disk checkpoint (`.agents/handoff.md`)**:
  - *Why*: Guarantees zero-state-loss thread handoff in 10 seconds even if an orchestrator ever stops or T3 restarts.
- **Dynamic single-source model registry (`models.json` + `scripts/sync-models.py` + `model-refresh`)**:
  - *Why*: New frontier models can win any role without editing 5 files, while enforcing cross-vendor review diversity and Pareto effort defaults automatically.
- **Ecosystem radar (`stack-radar`) + Prune-on-Upgrade rule (`/no-prose` + `/eval`)**:
  - *Why*: Keeps `estack` current with upstream `pstack`, harness releases, and verified agentic patterns while deleting rules that smarter models outgrow.
- **Pareto effort defaults (`medium`/`high`, escalate only on failure) + GPT-6.3 Astra `<220K` context guardrail**:
  - *Why*: ~40–55% lower thinking-token burn vs `xhigh` while keeping ~97% of coding/review benchmark accuracy; avoids Astra's 2× pricing cliff at 272K tokens.
- **3-harness deterministic `PreToolUse` safety hook (`hooks/safety-guard.py`)**:
  - *Why*: Zero-token protection against catastrophic shell commands across Antigravity, Claude Code, and Codex.

### Passed / Deferred
- **Custom standalone orchestrator daemon**: Unnecessary—T3 Code natively provides cross-provider `delegate_task`, worktrees, shared browser (`preview_*`), PR tools, and `schedule_task`.
- **Rewriting `pstack` playbooks by hand**: Rejected in favor of pulling MIT-licensed `backnotprop/pstack` verbatim (`update-pstack.sh`) so Lauren Tan's exact stop conditions stay intact and updatable.
- **Defaulting any role to `max` / `ultra` effort**: Rejected—3×–5× cost blowup for 1–3 index points; cross-vendor unstick debugging (`Attack the Premise`) beats cranking effort on a stuck model.
