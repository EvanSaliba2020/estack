# Global Engineering Rules (`~/.agent-stack/RULES.md`)

Shared rules across **Claude Code**, **Antigravity (Gemini)**, and **Codex** inside **T3 Code**. Repo-local `AGENTS.md` files override or extend these rules.

## 1. Workflow Engine (`pstack` + Dynamic Model Roster)

- Use verbatim **`pstack`** (`poteto-mode` and its 22 playbooks, 24 principles, `interrogate`, `arena`, `tdd`, `unslop`, `no-comments`, `statechart`, `benchmark-checklist`, `create-verification-skill`) for rigorous engineering work.
- Read `~/.agent-stack/ACTIVE-ROLES.md` (auto-generated from `~/.agent-stack/models.json`) and `~/.agent-stack/t3-pstack-adapter.md` before delegating in T3 Code. Model assignments live **only** in `models.json` so newer frontier winners replace older models cleanly via `model-refresh`.

## 2. Capability-Based Roles (Resolved via `ACTIVE-ROLES.md`)

Call `orchestrator_capabilities` once per thread before delegating to confirm active provider/model IDs.

- **`lead_systems` (Lead & Core/Backend Systems)**:
  - Default orchestrator driving `poteto-mode` in the main thread (`defaultEffort` for features/refactors; `hardEffort` for complex architecture, `bug-fix`, `perf-issue`, `hillclimb`).
  - Owns architecture, planning, backend APIs, DB/migrations, auth, infra, and core simulation/domain engines.
- **`systems_wingman` (Small-Task Offload, `swarm` Sweeps & Unstick Debugger)**:
  - Different vendor from `lead_systems`. Receives smaller well-scoped dev tasks (CRUD/endpoints, isolated fixes, utilities, boilerplate, mechanical refactors) and parallel `swarm` worktrees at `defaultEffort` to conserve `lead_systems` quota.
  - Also acts as **#1 backup Lead** (`hardEffort`), **3rd `arena` runner**, **cross-vendor unstick debugger**, and **high-risk 2nd `interrogate` adversary**.
- **`ui_visual` (UI/UX, `visual-parity` & Frontend Craft)**:
  - Owns frontend UI/UX, design systems, responsive/a11y states, browser checks (`preview_*`), and visual/game HUD assets (`ui-ux` at `defaultEffort`; `visual-parity` at `hardEffort`).
- **`review_audit` (Adversarial Review, Testing & Deep Audits)**:
  - Always a **different vendor** from whoever authored the code. Owns test suites, proof-backed `/interrogate` reviews, `arena` cross-judging, and standalone audits (`deep-audit`) at `hardEffort`.

## 3. Effort Discipline, Unstick Rule & Authorized Fallbacks

- **Pareto effort first**: Start at each role's `defaultEffort` / `hardEffort` from `ACTIVE-ROLES.md`. Escalate one step only on verification failure or critical security/architecture work. Never default to `max` or `ultra`.
- **Cross-vendor "Unstick" rule (`Attack the Premise`)**: After **2 failed fix attempts** on the same bug or check, delegate a fresh root-cause hunt to a different vendor (`systems_wingman`, or `review_audit` if `systems_wingman` is leading) at `hardEffort` before escalating the same model to `xhigh`/`max`.
- **Context hygiene**: Respect any `contextSoftCapTokens` listed in `ACTIVE-ROLES.md` (pass pointer-only `file:line` briefs instead of pasting large files).
- **Authorized fallback ladders**: If the primary provider/model for any role is unavailable or hits a usage/rate limit, automatically step down that role's ordered fallback list in `ACTIVE-ROLES.md` (filtered via `orchestrator_capabilities`) and announce the switch in one line. Never self-review: if a fallback puts the author on the same vendor as `review_audit`, step down `review_audit`'s fallbacks to a different vendor.
- **Mid-task cap recovery**: If the user switches to a fallback thread after a provider hits its cap, reconstruct state from `git status`, `git diff`, recent commits, and `t3_thread_read`, then resume via `pstack`'s `session-pickup` playbook.

## 4. Engineering Guardrails

- **Full-Stack**: Keep types/contracts synced across DB schema, API boundary, and UI. Handle loading, empty, error, and happy states explicitly. Never weaken auth/validation to pass tests.
- **Game Dev** *(when applicable)*: Playable vertical slice first. Keep simulation/rules/math deterministic and decoupled from rendering/input for headless testing. Respect fixed-timestep math and avoid hot-loop allocations.

## 5. Personal Overlay Skills (Alongside `pstack`)

- `model-refresh`: Research newly released frontier models across providers, compare Pareto effort curves, and update `models.json` so the best model holds each role.
- `new-project`: Scaffold a brand-new repo from scratch into a verified walking skeleton with `AGENTS.md`.
- `repo-init`: Bootstrap an existing repo with a single canonical `AGENTS.md` (and offer `create-verification-skill`).
- `ui-ux`: Frontend craft, design systems, T3 shared browser checks (`preview_*`), and visual/HUD polish for the active `ui_visual` model.
- `deep-audit`: Deep security, performance, a11y, or frame-budget audit for the active `review_audit` model (with interactive `html_preview` charts).
