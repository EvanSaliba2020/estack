# estack

A global, **model-agnostic** multi-model agentic development stack for **T3 Code**—combining **Lauren Tan's verbatim `pstack`** (`backnotprop/pstack`, MIT) with a dynamic capability-based model roster across **Claude Code**, **Antigravity (Gemini)**, and **Codex**.

Instead of hardcoding model names across rules and skills, `estack` stores all model rankings, effort sweet spots, and fallback ladders in **one single source of truth (`models.json`)**. Whenever a stronger frontier model releases, run the **`model-refresh`** skill to benchmark candidates, confirm the new roster, and regenerate every harness config atomically.

## Install (macOS & Linux)

```bash
git clone https://github.com/EvanSaliba2020/estack.git ~/.agent-stack
~/.agent-stack/update-pstack.sh
```

`update-pstack.sh` clones upstream `pstack` into `~/.agent-stack/upstream-pstack` (ignored by git) and runs `install.sh`, which generates `pstack-models.md` + `ACTIVE-ROLES.md` from `models.json` and non-destructively wires rules, skills, subagents, and the zero-token safety hook into:
- **Antigravity** (`~/.gemini/config/` — loads `pstack` as a plugin so `/pstack:swarm` doesn't collide with built-in `/swarm`)
- **Claude Code** (`~/.claude/`)
- **Codex** (`~/.codex/`)
- **Shared model config** (`~/.agents/pstack-models.md`)

*(Existing files are backed up with a `.bak.<timestamp>` suffix before any edit.)*

## Capability-Based Roles (See [ACTIVE-ROLES.md](./ACTIVE-ROLES.md) for Live Winners)

Roles stay fixed while models upgrade underneath them:

| Role | What It Owns | Current Winner *(2026-12-28)* | Default → Hard Effort |
| :--- | :--- | :--- | :--- |
| **`lead_systems`** | Orchestration (`poteto-mode`), architecture, backend APIs, DB/migrations, auth, core engines | `claudeAgent` / `claude-opus-5-6` | `medium` → `high` |
| **`systems_wingman`** | Small-task offload, parallel `swarm` worktrees, cross-vendor unstick debugging, #1 backup Lead | `codex` / `gpt-6.3-astra` | `medium` → `high` (`<220K` ctx) |
| **`ui_visual`** | Frontend UI/UX, design systems, responsive/a11y polish, `visual-parity`, T3 browser checks (`ui-ux`) | `antigravity` / `gemini-4-neon` | `medium` → `high` |
| **`review_audit`** | Proof-backed adversarial review (`interrogate`), testing, `arena` cross-judge, `deep-audit` *(enforced different vendor from `lead_systems`)* | `antigravity` / `gemini-4-neon` (+ `gpt-6.3-astra` on high-risk diffs) | `high` |

## Keeping Up With New Frontier Models (`model-refresh`)

When a new Claude, Gemini, or GPT/Codex model drops (or on a monthly T3 `schedule_task`):
1. Say **"Run `model-refresh`"** in T3 Code.
2. The agent runs `orchestrator_capabilities(refresh: true)`, benchmarks newly available models on coding/UI/review/Pareto token cost, renders a comparison chart, and proposes an updated `models.json` (enforcing cross-vendor review diversity and Pareto effort defaults).
3. On your approval, `scripts/sync-models.py` + `install.sh` atomically regenerate `pstack-models.md` and `ACTIVE-ROLES.md` across all 3 harnesses.

## What's Included

- `models.json` — Single source of truth for model rankings, Pareto effort tiers, context caps, and fallback ladders.
- `scripts/sync-models.py` — Validates invariants (cross-vendor review, no default `max`/`ultra`) and generates `pstack-models.md` + `ACTIVE-ROLES.md`.
- `RULES.md` — Model-agnostic global rules loaded by Claude Code, Antigravity, and Codex.
- `t3-pstack-adapter.md` — Bridges `pstack` to T3 Code's cross-provider `delegate_task`, worktrees, shared browser (`preview_*`), interactive charts (`html_preview`), and PR tools.
- `hooks/safety-guard.py` — Deterministic zero-token `PreToolUse` safety hook wired across **all 3 harnesses** (Antigravity, Claude Code, and Codex) blocking catastrophic shell commands.
- `skills/` — 5 provider-agnostic overlay skills complementing `pstack`:
  - `model-refresh` — Discovers new models, researches benchmarks & effort curves, and updates `models.json`.
  - `new-project` — Scaffolds a brand-new repo from scratch into a verified walking skeleton with `AGENTS.md`.
  - `repo-init` — Creates a single canonical `AGENTS.md` for an existing repo.
  - `ui-ux` — Frontend craft, design systems, T3 shared browser checks, and visual/HUD polish.
  - `deep-audit` — Security, performance, a11y, and architecture audits with interactive charts.
- `install.sh` / `update-pstack.sh` — Idempotent installer and upstream `pstack` updater.

## Daily Cheat Sheet (In T3 Code)

- **Brand-new project from scratch:** *"Run `new-project` to scaffold \<your app idea\>."*
- **Existing repo onboarding:** *"Run `repo-init` to bootstrap this repo."*
- **Feature, bug fix, refactor, perf hillclimb, or prototype:** *"`/poteto-mode` \<your goal\>"*
- **Proof-backed cross-model review:** *"`/interrogate` review this diff."*
- **3-vendor architecture bakeoff:** *"`/arena` \<design choice\>."*
- **Deep audit (security, perf, a11y):** *"Delegate an audit using `deep-audit`."*
- **Re-rank models when a new release drops:** *"Run `model-refresh`."*
- **Pull latest upstream `pstack`:** `~/.agent-stack/update-pstack.sh`

## Credits & License

- Built on top of **[pstack](https://github.com/cursor/plugins/tree/main/pstack)** by **Lauren Tan (`@poteto`)**, pulled verbatim from the standalone mirror **[backnotprop/pstack](https://github.com/backnotprop/pstack)** (MIT License).
- This overlay repository is licensed under the [MIT License](./LICENSE).
