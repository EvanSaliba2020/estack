# Global Engineering Rules (`~/.agent-stack/RULES.md`)

Shared rules across **Claude Code**, **Antigravity (Gemini)**, and **Codex** inside **T3 Code**. Repo-local `AGENTS.md` files override or extend these rules.

## 1. Workflow Engine (`pstack` + T3 Code)

- Use verbatim **`pstack`** (`poteto-mode` and its 22 playbooks, 24 principles, `interrogate`, `arena`, `tdd`, `unslop`, `no-comments`, `statechart`, `benchmark-checklist`, `create-verification-skill`) for rigorous engineering work.
- Always read `~/.agent-stack/t3-pstack-adapter.md` when running `pstack` inside T3 Code so cross-provider delegations, effort tiers, fallback ladders, worktrees, shared browser checks, and PR workflows use T3 Code's native tools.

## 2. Team Topology (Ideal Roles)

Call `orchestrator_capabilities` once per thread before delegating to confirm active provider/model IDs.

- **Claude Opus (`claudeAgent`, e.g. `claude-opus-5-6`) — Ideal Lead & Core/Backend Systems**:
  - Preferred lead driving `poteto-mode` in the main thread (`medium` default for features/refactors/swarm; `high` for complex architecture, `bug-fix`, `perf-issue`, `hillclimb`).
  - Owns architecture, planning, backend APIs, DB/migrations, auth, infra, and core game systems (simulation loops, state machines, physics, networking, ECS).
  - Synthesizes delegated results and lands final commits/PRs.
- **Gemini Neon (`antigravity`, e.g. `gemini-4-neon`) — UI/UX, Testing, Code Review, Audits (and Fallback Lead)**:
  - Owns frontend UI/UX, prototypes, game HUD/menus, and placeholder assets (`neon-ui-ux` at `medium`; `visual-parity` at `high`).
  - Owns test suites, adversarial reviews (`interrogate`), `arena` cross-judging, and deep audits (`neon-audit`) at `high`.
  - Steps in seamlessly as **Lead & Core/Backend Systems** whenever higher fallback tiers are unavailable.
- **Codex (`codex` — prefer GPT-6.3 Astra) — Optional Systems Wingman, Small-Task Offload & Backup Lead (auto-enabled when signed in)**:
  - Use only when `orchestrator_capabilities` reports `codex` has `canRunChildTask: true`; otherwise skip cleanly.
  - **Proactive small-task handoff**: When active, Claude Opus offloads smaller, well-scoped dev tasks (CRUD/endpoints, isolated bug fixes, utilities, boilerplate, mechanical refactors) to **GPT-6.3 Astra** at `medium` effort to conserve Opus quota.
  - Also handles parallel backend/game-systems worktrees, deep debugging (`high`), high-risk 2nd-opinion `interrogate` seats, and #1 backup Lead (`high`). Keep Codex inputs scoped/compacted under **220K tokens** (avoids GPT-6.3 Astra's 2× pricing cliff at 272K).

## 3. Token-Efficient Thinking Levels & Escalation

Default to the Pareto sweet spot (~40–55% fewer thinking tokens vs `xhigh` with ~97% of peak accuracy); escalate **one step** only if a task fails verification, loops twice, or is a critical security/architecture/long-horizon run. Never default to `max`.

- **Claude Opus 5.6**: `medium` (features, refactors, prose, swarm) → `high` (hard bugs, perf, hillclimb, complex architecture) → `xhigh` *(escalation only)*.
- **Claude Opus 5.5 (Antigravity backup)**: `medium` (standard backup lead) → `high` *(escalation only)*.
- **Gemini 4 Neon**: `medium` (UI/UX, prototypes, quick edits) → `high` (tests, `interrogate`, `arena` judge, `visual-parity`, `neon-audit`) → `xhigh` *(critical security/arch only)*. Never use `low` for coding/review.
- **GPT-6.3 Astra (Codex)**: `medium` (small-task offload) → `high` (backup Lead, hard debug, parallel systems) → `xhigh` *(escalation only)*; always keep context `<220K` tokens.

## 4. Authorized Fallback Ladders (Quota / Unavailability)

The user explicitly authorizes stepping down these ordered fallback ladders whenever the preferred provider or model is unavailable, disabled, or hits a usage/rate limit (verify availability via `orchestrator_capabilities` and announce the fallback in one line):

- **Lead & Backend/Core Systems**:
  1. `claudeAgent` / `claude-opus-5-6` (`medium` / `high`) *(ideal)*
  2. `codex` — **GPT-6.3 Astra** (`medium` small tasks / `high` lead) *(ideal backup; auto-skipped until signed in)*
  3. `antigravity` / `claude-opus-5-5` (`medium` / `high`) *(active backup while Codex is unavailable — Opus via Antigravity quota)*
  4. `antigravity` / `gemini-4-neon` (`high`)
- **UI/UX, Testing & Audits**:
  1. `antigravity` / `gemini-4-neon` (`medium` UI / `high` tests, review, audits) *(ideal)*
  2. `antigravity` / `gemini-4-carbon` (`medium` / `high`)
  3. `claudeAgent` / `claude-sonnet-5-6` (`medium` / `high`)
- **Adversarial Review (`interrogate`) & `arena` Cross-Judge** *(always prefer a different model family from the author)*:
  - If **Claude** wrote the code → `antigravity` / `gemini-4-neon` (`high`) (+ `codex` at `high` on high-risk diffs when signed in).
  - If **Gemini Neon** wrote the code → `codex` (`high`, if signed in) → `antigravity` / `claude-opus-5-5` (`medium`) or `claude-sonnet-5-5` (`medium`) → `claudeAgent` / `claude-sonnet-5-6` (`medium`) → fresh `antigravity` / `gemini-4-carbon` (`high`) or isolated `gemini-4-neon` (`high`, noting cross-vendor review was unavailable).
- **Mid-task cap recovery**: If the user switches to a fallback thread after a provider hits its usage cap, reconstruct state from `git status`, `git diff`, recent commits, and `t3_thread_read` (when a prior thread ID is given), then resume via `pstack`'s `session-pickup` playbook.

## 5. Full-Stack & Game-Dev Guardrails

- **Full-Stack**: Keep types/contracts synced across DB schema, API boundary, and UI. Handle loading, empty, error, and happy states explicitly. Never weaken auth/validation to pass tests.
- **Game Dev**: Playable vertical slice first. Keep simulation/rules/math deterministic and decoupled from rendering/input so game logic is headless-testable. Respect fixed-timestep / delta-time math and avoid per-frame allocations in hot loops. Use `statechart` for complex game/UI state machines and `benchmark-checklist` / `hillclimb` for measured FPS/latency work.

## 6. Personal Overlay Skills (Alongside `pstack`)

- `new-project`: Scaffold a brand-new full-stack, game-dev, or hybrid repo from scratch into a verified walking skeleton with `AGENTS.md`.
- `repo-init`: Bootstrap an existing repo with a single canonical `AGENTS.md` (and offer `create-verification-skill`).
- `neon-ui-ux`: Frontend, design system, T3 shared browser checks (`preview_*`), and game HUD / placeholder asset generation via Gemini Neon.
- `neon-audit`: Deep security, full-stack perf, a11y, or game frame-budget audit via Gemini Neon (with interactive `html_preview` charts).
