# estack

A global, **model-agnostic**, **fault-tolerant** multi-model agentic development stack for **T3 Code**—combining **Lauren Tan's verbatim `pstack`** (`backnotprop/pstack`, MIT) with a Control-Plane / Worker-Plane architecture across **Antigravity (Gemini)**, **Claude Code**, and **Codex**.

### Why `estack` Works

- **Never stalls mid-project:** Separates a high-headroom, 1M-context **Control Plane (`orchestrator`)** from rate-limited flagship **Specialist Workers** (`backend_systems`, `systems_wingman`, `ui_visual`, `review_audit`). If Claude or Codex caps out mid-feature, the orchestrator stays alive and fails over live to the next tier—and persists phase checkpoints to `.agents/handoff.md` so any thread can resume in 10 seconds.
- **Always uses the strongest models:** All rankings, Pareto effort defaults, context caps, and fallback ladders live in **one file (`models.json`)**. Run **`model-refresh`** when new models release to re-benchmark and regenerate every harness config atomically.
- **Never falls behind agentic trends (without bloating):** Run **`stack-radar`** periodically (or on a monthly T3 `schedule_task`) to track upstream `pstack`, harness releases, and verified engineering trends while pruning obsolete rules via `/no-prose`.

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

## Control Plane vs. Worker Plane (See [ACTIVE-ROLES.md](./ACTIVE-ROLES.md))

Open your main T3 Code thread on the **`orchestrator`** model (`Gemini Neon` at `medium`, or `Orchestrator (Neon)`), and let it dispatch fresh scoped `delegate_task` bursts to specialists:

| Role | Plane | What It Owns | Current Winner *(2026-12-28)* | Default → Hard |
| :--- | :--- | :--- | :--- | :--- |
| **`orchestrator`** | Control (Main Thread) | Planning (`/poteto-mode`), `.agents/handoff.md` checkpoints, live worker failover, synthesis, PRs | `antigravity` / `gemini-4-neon` *(or `Orchestrator (Neon)`)* | `medium` → `high` |
| **`backend_systems`** | Worker (`delegate_task`) | Core architecture, backend APIs, DB/migrations, auth, complex systems | `claudeAgent` / `claude-opus-5-6` → live failover to `gpt-6.3-astra` → `claude-opus-5-5` | `medium` → `high` |
| **`systems_wingman`** | Worker (`delegate_task`) | Small-task offload, parallel `swarm` worktrees, cross-vendor unstick debugging | `codex` / `gpt-6.3-astra` | `medium` → `high` (`<220K` ctx) |
| **`ui_visual`** | Worker (`delegate_task`) | Frontend UI/UX, design systems, `visual-parity`, T3 browser checks (`ui-ux`) | `antigravity` / `gemini-4-neon` | `medium` → `high` |
| **`review_audit`** | Worker (`delegate_task`) | Fresh cross-vendor `/interrogate` review, testing, `arena` cross-judge, `deep-audit` | `antigravity` / `gemini-4-neon` (+ `gpt-6.3-astra` on high-risk diffs) | `high` |

## What's Included

- `models.json` — Single source of truth for all 5 roles, Pareto effort tiers, context caps, and live failover ladders.
- `scripts/sync-models.py` — Validates invariants (cross-vendor review, no default `max`/`ultra`) and generates `pstack-models.md` + `ACTIVE-ROLES.md`.
- `RULES.md` — Model-agnostic global rules loaded by Antigravity, Claude Code, and Codex.
- `t3-pstack-adapter.md` — Bridges `pstack` to T3 Code's cross-provider `delegate_task`, `.agents/handoff.md` checkpoints, worktrees, shared browser (`preview_*`), charts (`html_preview`), and PR tools.
- `EVOLUTION.md` — Dated decision log of adopted upgrades, pruned rules, and rejected trends.
- `hooks/safety-guard.py` — Deterministic zero-token `PreToolUse` safety hook wired across **all 3 harnesses** (Antigravity, Claude Code, Codex) blocking catastrophic shell commands.
- `skills/` — 6 provider-agnostic overlay skills complementing `pstack`:
  - `model-refresh` — Discovers new frontier models, benchmarks Pareto effort curves, and updates `models.json`.
  - `stack-radar` — Audits upstream `pstack`, harness releases, and agentic-dev trends; triages Adopt / Test / Prune / Pass and logs to `EVOLUTION.md`.
  - `new-project` — Scaffolds a brand-new repo from scratch into a verified walking skeleton with `AGENTS.md`.
  - `repo-init` — Creates a single canonical `AGENTS.md` for an existing repo and gitignores `.agents/handoff.md`.
  - `ui-ux` — Frontend craft, design systems, T3 shared browser checks, and visual/HUD polish.
  - `deep-audit` — Security, performance, a11y, and architecture audits with interactive charts.
- `install.sh` / `update-pstack.sh` — Idempotent installer and upstream `pstack` updater.

## Daily Cheat Sheet (From Your `orchestrator` Thread in T3 Code)

- **Brand-new project from scratch:** *"Run `new-project` to scaffold \<your app idea\>."*
- **Existing repo onboarding:** *"Run `repo-init` to bootstrap this repo."*
- **Feature, bug fix, refactor, perf hillclimb, or prototype:** *"`/pstack:poteto-mode` \<your goal\>"* (or `/poteto-mode` in Claude Code)
- **Proof-backed cross-model review:** *"`/pstack:interrogate` review this diff."*
- **3-vendor architecture bakeoff:** *"`/pstack:arena` \<design choice\>."*
- **Deep audit (security, perf, a11y):** *"Delegate an audit using `deep-audit`."*
- **Resume after a restart or provider outage:** *"Resume from `.agents/handoff.md`."*
- **Stay current (models + trends):** *"Run `model-refresh` and `stack-radar`."*
- **Optional monthly auto-radar in T3 Code:** Say *"Schedule a monthly read-only task on the 1st at 10am to run `model-refresh` and `stack-radar` and report proposed upgrades without editing files."*

## Credits & License

- Built on top of **[pstack](https://github.com/cursor/plugins/tree/main/pstack)** by **Lauren Tan (`@poteto`)**, pulled verbatim from the standalone mirror **[backnotprop/pstack](https://github.com/backnotprop/pstack)** (MIT License).
- This overlay repository is licensed under the [MIT License](./LICENSE).
