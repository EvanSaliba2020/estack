# Global Engineering Rules (`~/.agent-stack/RULES.md`)

Shared rules across **Claude Code**, **Antigravity (Gemini)**, and **Codex** inside **T3 Code**. Repo-local `AGENTS.md` files override or extend these rules.

## 1. Workflow Engine (`pstack` + T3 Code)

- Use verbatim **`pstack`** (`poteto-mode` and its 22 playbooks, 24 principles, `interrogate`, `arena`, `tdd`, `unslop`, `no-comments`, `statechart`, `benchmark-checklist`, `create-verification-skill`) for rigorous engineering work.
- Always read `~/.agent-stack/t3-pstack-adapter.md` when running `pstack` inside T3 Code so cross-provider delegations, effort tiers, fallback ladders, worktrees, shared browser checks, and PR workflows use T3 Code's native tools.

## 2. Team Topology (3-Provider Stack)

Call `orchestrator_capabilities` once per thread before delegating to confirm active provider/model IDs.

- **Claude Opus (`claudeAgent` / `claude-opus-5-6`) — Lead & Core/Backend Systems**:
  - Default lead driving `poteto-mode` in the main thread (`medium` for features/refactors; `high` for complex architecture, `bug-fix`, `perf-issue`, `hillclimb`).
  - Owns architecture, planning, backend APIs, DB/migrations, auth, infra, and core game systems (simulation loops, state machines, physics, networking, ECS).
  - Synthesizes delegated results and lands final commits/PRs.
- **Codex (`codex` / `gpt-6.3-astra`, `reasoningEffort`) — Systems Wingman, Small-Task Offload, Swarm Sweeps & #1 Backup Lead**:
  - Use whenever `orchestrator_capabilities` reports `codex` has `canRunChildTask: true` (otherwise auto-skip cleanly).
  - **Proactive small-task & `swarm` offload**: Claude Opus offloads smaller, well-scoped dev tasks (CRUD/endpoints, isolated bug fixes, utilities, boilerplate, mechanical refactors) and parallel `swarm` worktree sweeps to **`gpt-6.3-astra`** at `reasoningEffort: "medium"` to preserve Opus quota.
  - Serves as the **#1 backup Lead** (`high`), **3rd `arena` runner**, **cross-vendor unstick debugger** (`high`), and **2nd independent `interrogate` adversary** (`high`) on high-risk diffs (auth, billing, destructive migrations, concurrency, netcode).
  - **Context cliff guardrail**: Pass pointer-only briefs (`file:line`, focused scopes) so Codex stays under **220K input tokens** (avoids `gpt-6.3-astra`'s 2× pricing cliff at 272K).
- **Gemini Neon (`antigravity` / `gemini-4-neon`, `thought_level`) — UI/UX, Testing, Code Review, Audits & Fallback Lead**:
  - Owns frontend UI/UX, prototypes, game HUD/menus, and placeholder assets (`neon-ui-ux` at `medium`; `visual-parity` at `high`).
  - Owns test suites, primary adversarial reviews (`interrogate`), `arena` cross-judging, and deep audits (`neon-audit`) at `high`.
  - Steps in as Lead whenever higher fallback tiers are unavailable.

## 3. Token-Efficient Thinking Levels, Unstick Rule & Escalation

Default to the Pareto sweet spot (~40–55% fewer thinking tokens vs `xhigh` with ~97% of peak accuracy); escalate **one step** only if a task fails verification or is a critical security/architecture/long-horizon run. Never default to `max`.

- **Cross-vendor "Unstick" Rule (`Attack the Premise`)**: When the active Lead fails the same bug or verification gate **twice**, bounce a fresh root-cause investigation to a different model family (**`codex/gpt-6.3-astra`** at `high`, or **`antigravity/gemini-4-neon`** at `high` if Codex is leading) *before* escalating to `opus xhigh`/`max`. Switching model families breaks fixation bias faster and cheaper.
- **Claude Opus 5.6**: `medium` (features, refactors, prose) → `high` (hard bugs, perf, hillclimb, complex architecture) → `xhigh` *(escalation only)*.
- **Claude Opus 5.5 (Antigravity backup)**: `medium` (standard backup lead) → `high` *(escalation only)*.
- **GPT-6.3 Astra (Codex)**: `medium` (small-task offload, `swarm`, `arena`) → `high` (backup Lead, unstick debug, high-risk `interrogate`, parallel core systems) → `xhigh` *(escalation only)*; keep input `<220K` tokens.
- **Gemini 4 Neon**: `medium` (UI/UX, prototypes, quick edits) → `high` (tests, `interrogate`, `arena` judge, `visual-parity`, `neon-audit`) → `xhigh` *(critical security/arch only)*. Never use `low` for coding/review.

## 4. Authorized Fallback Ladders (Quota / Unavailability)

The user explicitly authorizes stepping down these ordered fallback ladders whenever the preferred provider or model is unavailable, disabled, or hits a usage/rate limit (verify availability via `orchestrator_capabilities` and announce the fallback in one line):

- **Lead & Backend/Core Systems**:
  1. `claudeAgent` / `claude-opus-5-6` (`effort`: `medium` / `high`) *(ideal)*
  2. `codex` / `gpt-6.3-astra` (`reasoningEffort`: `medium` small tasks / `high` lead) *(#1 backup)*
  3. `antigravity` / `claude-opus-5-5` (`thought_level`: `medium` / `high`) *(Antigravity quota)*
  4. `antigravity` / `gemini-4-neon` (`thought_level`: `high`)
- **UI/UX, Testing & Audits**:
  1. `antigravity` / `gemini-4-neon` (`medium` UI / `high` tests, review, audits) *(ideal)*
  2. `antigravity` / `gemini-4-carbon` (`medium` / `high`)
  3. `claudeAgent` / `claude-sonnet-5-6` (`medium` / `high`)
- **Adversarial Review (`interrogate`) & `arena` Cross-Judge** *(always prefer a different model family from the author)*:
  - Author = **Claude** → `antigravity` / `gemini-4-neon` (`high`) (+ `codex` / `gpt-6.3-astra` at `high` on high-risk diffs).
  - Author = **Codex** → `antigravity` / `gemini-4-neon` (`high`) (+ `claudeAgent` / `claude-opus-5-6` `medium` on high-risk diffs if available).
  - Author = **Gemini Neon** → `codex` / `gpt-6.3-astra` (`high`) → `antigravity` / `claude-opus-5-5` (`medium`) → `claudeAgent` / `claude-sonnet-5-6` (`medium`) → fresh `antigravity` / `gemini-4-carbon` (`high`).
- **Mid-task cap recovery**: If the user switches to a fallback thread after a provider hits its usage cap, reconstruct state from `git status`, `git diff`, recent commits, and `t3_thread_read` (when a prior thread ID is given), then resume via `pstack`'s `session-pickup` playbook.

## 5. Full-Stack & Game-Dev Guardrails

- **Full-Stack**: Keep types/contracts synced across DB schema, API boundary, and UI. Handle loading, empty, error, and happy states explicitly. Never weaken auth/validation to pass tests.
- **Game Dev**: Playable vertical slice first. Keep simulation/rules/math deterministic and decoupled from rendering/input so game logic is headless-testable. Respect fixed-timestep / delta-time math and avoid per-frame allocations in hot loops. Use `statechart` for complex game/UI state machines and `benchmark-checklist` / `hillclimb` for measured FPS/latency work.

## 6. Personal Overlay Skills (Alongside `pstack`)

- `new-project`: Scaffold a brand-new full-stack, game-dev, or hybrid repo from scratch into a verified walking skeleton with `AGENTS.md`.
- `repo-init`: Bootstrap an existing repo with a single canonical `AGENTS.md` (and offer `create-verification-skill`).
- `neon-ui-ux`: Frontend, design system, T3 shared browser checks (`preview_*`), and game HUD / placeholder asset generation via Gemini Neon.
- `neon-audit`: Deep security, full-stack perf, a11y, or game frame-budget audit via Gemini Neon (with interactive `html_preview` charts).
