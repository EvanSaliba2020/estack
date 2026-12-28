# Global Engineering Rules (`~/.agent-stack/RULES.md`)

Shared rules across **Claude Code**, **Antigravity (Gemini)**, and **Codex** inside **T3 Code**. Repo-local `AGENTS.md` files override or extend these rules.

## 1. Workflow Engine (`pstack` + Dynamic Model Roster)

- Use verbatim **`pstack`** (`poteto-mode` and its 22 playbooks, 24 principles, `interrogate`, `arena`, `tdd`, `unslop`, `no-comments`, `statechart`, `benchmark-checklist`, `create-verification-skill`) for rigorous engineering work.
- Read `~/.agent-stack/ACTIVE-ROLES.md` (auto-generated from `~/.agent-stack/models.json`) and `~/.agent-stack/t3-pstack-adapter.md` before delegating in T3 Code. Model assignments live **only** in `models.json` so newer frontier winners replace older models cleanly via `model-refresh`.

## 2. Control Plane vs. Worker Plane (Resolved via `ACTIVE-ROLES.md`)

Call `orchestrator_capabilities` once per thread before delegating to confirm active provider/model IDs.

- **`orchestrator` (Always-On Control Plane — Main Thread)**:
  - Runs on a high-headroom, large-context model (`ACTIVE-ROLES.md`) so the coordinating thread **never stalls mid-project**.
  - Drives `/poteto-mode`, frames vertical slices, maintains `.agents/handoff.md`, dispatches fresh scoped `delegate_task` bursts to specialist workers, catches worker quota errors to fail over live, synthesizes results, and lands commits/PRs.
  - Keep the main thread thin—delegate heavy implementation bursts rather than burning multi-turn history on rate-limited flagship models.
- **`backend_systems` (Primary Heavy Backend & Core Systems Coder — Delegated)**:
  - Runs as fresh, tightly scoped `delegate_task` bursts (`defaultEffort` for standard features/refactors; `hardEffort` for complex architecture, `bug-fix`, `perf-issue`, `hillclimb`).
  - Owns backend APIs, DB/migrations, auth, infra, and core domain/simulation engines.
- **`systems_wingman` (Small-Task Offload, `swarm` Sweeps & Unstick Debugger — Delegated)**:
  - Different vendor from `backend_systems`. Takes smaller well-scoped dev tasks (CRUD/endpoints, isolated fixes, utilities, boilerplate, mechanical refactors), parallel `swarm` worktrees, #1 live failover for `backend_systems`, 3rd `arena` runner, cross-vendor unstick debugging, and high-risk 2nd `interrogate` adversary.
- **`ui_visual` (UI/UX, `visual-parity` & Frontend Craft — Delegated)**:
  - Owns frontend UI/UX, design systems, responsive/a11y states, browser checks (`preview_*`), and visual/HUD polish (`ui-ux` at `defaultEffort`; `visual-parity` at `hardEffort`).
- **`review_audit` (Adversarial Review, Testing & Deep Audits — Always Fresh Delegated)**:
  - Always a **different vendor** from whichever worker authored the code. Owns test suites, proof-backed `/interrogate` reviews, `arena` cross-judging, and standalone audits (`deep-audit`) at `hardEffort`.

## 3. Resilience, Effort Discipline & Self-Evolution

- **Disk checkpoint (`.agents/handoff.md`, gitignored)**: After every completed phase and before pausing, `orchestrator` updates `.agents/handoff.md` with: Goal, Completed Phases + Commit SHAs, Active Branches/Worktrees, Next Exact Step, and Open Findings. Any new thread on any model resumes cleanly from it in 10 seconds.
- **Pareto effort first**: Start at each role's `defaultEffort` / `hardEffort` from `ACTIVE-ROLES.md`. Escalate one step only on verification failure or critical security/architecture work. Never default to `max` or `ultra`.
- **Cross-vendor "Unstick" rule (`Attack the Premise`)**: After **2 failed fix attempts** on the same bug or gate, bounce a fresh root-cause hunt to a different vendor (`systems_wingman`, or `review_audit` if `systems_wingman` authored it) at `hardEffort` before escalating the same model to `xhigh`/`max`.
- **Context hygiene**: Respect any `contextSoftCapTokens` listed in `ACTIVE-ROLES.md` (pass pointer-only `file:line` briefs instead of pasting large files).
- **Live automatic failover**: If any delegated worker hits a usage/rate limit or is unavailable, `orchestrator` catches the error, announces the switch in one line, and immediately re-dispatches that slice to the next available tier in `ACTIVE-ROLES.md` (filtered via `orchestrator_capabilities`). Never self-review: if a failover puts the author on the same vendor as `review_audit`, step down `review_audit.fallbacks` to a different vendor.
- **Prune-on-Upgrade**: Pair `model-refresh` and `stack-radar` with `pstack`'s `/no-prose` and `/correct`—delete prose rules that smarter models outgrow and promote repeated guardrails into hooks/scripts.

## 4. Engineering Guardrails

- **Full-Stack**: Keep types/contracts synced across DB schema, API boundary, and UI. Handle loading, empty, error, and happy states explicitly. Never weaken auth/validation to pass tests.
- **Game Dev** *(when applicable)*: Playable vertical slice first. Keep simulation/rules/math deterministic and decoupled from rendering/input for headless testing. Respect fixed-timestep math and avoid hot-loop allocations.

## 5. Personal Overlay Skills (Alongside `pstack`)

- `estack-status`: Render a live inline T3 Code dashboard showing provider health, the active 5-role roster, and `.agents/handoff.md` progress.
- `model-refresh`: Research newly released frontier models across providers, compare Pareto effort curves, and update `models.json`.
- `stack-radar`: Audit upstream `pstack`, harness releases, and emerging agentic trends; triage into Adopt / Test via `/eval` / Prune / Pass and log in `EVOLUTION.md`.
- `new-project`: Scaffold a brand-new repo from scratch into a verified walking skeleton with `AGENTS.md` and T3 project scripts/default model.
- `repo-init`: Bootstrap an existing repo with a single canonical `AGENTS.md`, gitignore `.agents/handoff.md`, and wire T3 project scripts/default model.
- `ui-ux`: Frontend craft, design systems, T3 shared browser checks (`preview_*`), and visual/HUD polish for `ui_visual`.
- `deep-audit`: Deep security, performance, a11y, or architecture audit for `review_audit` (with interactive `html_preview` charts).
