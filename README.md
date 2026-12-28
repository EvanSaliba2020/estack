# estack

A global, multi-model agentic development stack for **T3 Code**—combining **Lauren Tan's verbatim `pstack`** (`backnotprop/pstack`, MIT) with a thin cross-provider overlay tailored for full-stack and game development across **Claude Code**, **Antigravity (Gemini)**, and **Codex**.

## Install (macOS & Linux)

```bash
git clone https://github.com/EvanSaliba2020/estack.git ~/.agent-stack
~/.agent-stack/update-pstack.sh
```

`update-pstack.sh` clones upstream `pstack` into `~/.agent-stack/upstream-pstack` (ignored by git) and runs `install.sh`, which non-destructively wires rules, skills, subagents, and the zero-token safety hook into:
- **Antigravity** (`~/.gemini/config/` — loads `pstack` as a plugin so `/pstack:swarm` doesn't collide with built-in `/swarm`)
- **Claude Code** (`~/.claude/`)
- **Codex** (`~/.codex/`)
- **Shared model config** (`~/.agents/pstack-models.md`)

*(Existing files are backed up with a `.bak.<timestamp>` suffix before any edit.)*

## Model Topology & Effort Sweet Spots

Defaults are tuned to the Pareto performance-per-token knee (~40–55% fewer thinking tokens vs. `xhigh` while keeping ~97% of peak accuracy). Agents escalate one tier only if a check fails, a loop repeats, or the task is critical security/architecture.

| Role | Provider / Model | Default Effort | Responsibilities |
| :--- | :--- | :--- | :--- |
| **Lead & Core Systems** | **Claude Opus** (`claudeAgent` / `claude-opus-5-6`) | `medium` features/refactors · `high` hard bugs/perf/arch | Drives `poteto-mode`, architecture, backend APIs, DB/migrations, auth, infra, and core game simulation/systems |
| **UI/UX, QA, Review & Audits** | **Gemini Neon** (`antigravity` / `gemini-4-neon`) | `medium` UI/prototypes · `high` tests, `interrogate`, `visual-parity`, audits | Frontend UI/UX, `visual-parity`, game HUD & placeholder sprites (`neon-ui-ux`), tests, `interrogate` reviews, `arena` cross-judge, and deep audits (`neon-audit`) |
| **Systems Wingman, Small-Task Offload, Swarm & Backup Lead** | **Codex** (`codex` / `gpt-6.3-astra`) | `medium` small tasks, `swarm`, `arena` · `high` lead, unstick debug, 2nd reviewer (`<220K` ctx) | Receives smaller well-scoped dev tasks & parallel `swarm` worktree sweeps from Opus (saving Opus quota), 3rd `arena` runner, cross-vendor unstick debugger, high-risk 2nd `interrogate` adversary, and #1 backup Lead |

## Fallback Behavior (Quota & Unavailability)

Authorized ordered fallback ladders are built into `RULES.md` and `t3-pstack-adapter.md`:

- **Lead & Backend/Core Systems:** `claudeAgent/claude-opus-5-6` → `codex` *(GPT-6.3 Astra — auto-skipped until signed in)* → `antigravity/claude-opus-5-5` *(Antigravity quota)* → `antigravity/gemini-4-neon` (`high`).
- **Reviewer Rotation:** Whenever Gemini Neon leads, adversarial review (`interrogate`) automatically rotates to a different model family (`codex` → `antigravity/claude-opus-5-5` or `claude-sonnet-5-5` → `claudeAgent/claude-sonnet-5-6` → fresh `gemini-4-carbon` / isolated `gemini-4-neon`).
- **Mid-task cap recovery:** Open a fallback thread in T3 Code and say *"Claude hit its usage cap — pick up where it left off"* to resume via `pstack`'s `session-pickup` playbook.

## What's Included

- `RULES.md` — Global rules loaded by Claude Code, Antigravity, and Codex.
- `t3-pstack-adapter.md` — Bridges `pstack` to T3 Code's cross-provider `delegate_task`, isolated worktrees, shared browser (`preview_*`), interactive charts (`html_preview`), and PR tools.
- `pstack-models.md` — Portable `opus` + `gemini-4-neon` role table compatible with both standalone Claude Code and T3 Code.
- `hooks/safety-guard.py` — Deterministic zero-token `PreToolUse` safety hook wired across **all 3 harnesses** (Antigravity, Claude Code, and Codex) blocking catastrophic shell commands (`rm -rf /|~|..`, force-push to `main`/`master`, `DROP DATABASE`/`SCHEMA`, `curl | sh`, raw disk writes).
- `skills/` — 4 personal overlay skills complementing `pstack`:
  - `new-project` — Scaffolds a brand-new full-stack, game-dev, or hybrid repo from scratch into a verified walking skeleton with `AGENTS.md`.
  - `repo-init` — Creates a single canonical `AGENTS.md` for an existing repo with full-stack & game-engine verification detection.
  - `neon-ui-ux` — Frontend polish, T3 shared browser checks, and game HUD/placeholder sprite generation.
  - `neon-audit` — Security, full-stack perf, a11y, and game frame-budget audits with interactive charts.
- `install.sh` / `update-pstack.sh` — Idempotent installer and upstream `pstack` updater.

## Daily Cheat Sheet (From Claude Opus — or Fallback Lead — in T3 Code)

- **Brand-new project from scratch:** *"Run `new-project` to scaffold \<your app/game idea\>."*
- **Existing repo onboarding:** *"Run `repo-init` to bootstrap this repo."*
- **Feature, bug fix, refactor, perf hillclimb, or prototype:** *"`/poteto-mode` \<your goal\>"*
- **Proof-backed cross-model review:** *"`/interrogate` review this diff."*
- **Game/UI state machine design:** *"`/statechart` design \<state machine\>."*
- **Deep audit (security, perf, a11y, game FPS/GC):** *"Delegate an audit to Gemini Neon using `neon-audit`."*
- **Pull latest upstream `pstack`:** `~/.agent-stack/update-pstack.sh`

## Credits & License

- Built on top of **[pstack](https://github.com/cursor/plugins/tree/main/pstack)** by **Lauren Tan (`@poteto`)**, pulled verbatim from the standalone mirror **[backnotprop/pstack](https://github.com/backnotprop/pstack)** (MIT License).
- This overlay repository is licensed under the [MIT License](./LICENSE).
