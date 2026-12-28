<p align="center">
  <img src="./assets/banner.svg" alt="estack: a multi-model AI dev stack for T3 Code" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/EvanSaliba2020/estack/actions/workflows/ci.yml"><img src="https://github.com/EvanSaliba2020/estack/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-34d399?style=flat-square" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Tools-Antigravity%20%C2%B7%20Claude%20Code%20%C2%B7%20Codex-6366f1?style=flat-square" alt="Antigravity, Claude Code, Codex" />
  <img src="https://img.shields.io/badge/Built%20For-T3%20Code-60a5fa?style=flat-square" alt="T3 Code" />
  <a href="https://github.com/backnotprop/pstack"><img src="https://img.shields.io/badge/Built%20On-verbatim%20pstack-a78bfa?style=flat-square" alt="Built on pstack" /></a>
  <img src="https://img.shields.io/badge/Platform-macOS%20%C2%B7%20Linux%20%C2%B7%20Windows-475569?style=flat-square" alt="macOS, Linux, and Windows" />
</p>

<p align="center">
  <a href="#requirements-and-alternatives">Requirements</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#evolves-with-you">Evolves with you</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#your-first-5-minutes">First 5 minutes</a> &nbsp;·&nbsp;
  <a href="#daily-cheat-sheet">Cheat sheet</a>
</p>

---

`estack` is a global configuration for AI coding tools in [T3 Code](https://t3.codes). You install it once on your machine, and it applies to every repository you open.

It combines Lauren Tan's verbatim [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) playbooks with a role-based setup across Antigravity (Gemini), Claude Code, and Codex. One long-context orchestrator runs your main chat and dispatches short, focused tasks to coding, UI, and review models.

- **Evolves on your terms.** `estack` checks for stronger models and new workflow practices when you ask, shows a comparison, and waits for your approval before changing anything.
- **Keeps running when quotas run out.** If Claude or Codex hits a usage limit mid-feature, the orchestrator thread stays alive and hands the slice to the next available model.
- **Checks code with a second model.** A different vendor reviews diffs and runs real tests, while a local safety hook blocks destructive shell commands at zero token cost.

---

## Requirements and alternatives

### Base requirements

- macOS, Linux, or Windows (PowerShell or WSL2) with `git` and `python3` or `python`.
- [T3 Code](https://t3.codes) for cross-provider delegation in one thread. Standalone Claude Code, Antigravity, and Codex CLIs also load the rules, skills, and safety hook.

### Recommended setup

`estack` works best when all 3 frontier providers are signed in inside T3 Code. Each provider handles the work it scores highest on and backs up the others:

1. **Gemini Neon** via Antigravity. Runs the main orchestrator thread (1M context window and high quota headroom), builds frontend UI, and runs code reviews.
2. **Claude Opus 5.6** via Claude Code. Writes backend APIs, database schemas, auth, and core application logic.
3. **GPT-6.3 Astra** via Codex. Handles smaller tasks, parallel file sweeps, backup backend coding when Claude hits a limit, and second-opinion reviews on risky changes.

### Alternatives if you do not have all 3

You do not need to edit config files to use fewer providers. `estack` checks `orchestrator_capabilities` at runtime and routes around any provider that is signed out or disabled.

| Providers you have | How `estack` runs | Tradeoffs |
| :--- | :--- | :--- |
| **All 3** (Neon, Opus 5.6, Astra) | Neon orchestrates and handles UI and reviews. Opus writes core backend code. Astra takes small tasks, parallel sweeps, and live failover. | Highest reliability and longest quota life across all providers. |
| **Antigravity + Claude Code** | Neon orchestrates, builds UI, and reviews. Opus writes backend code. Antigravity's hosted Claude Opus 5.5 acts as the backup coder. | Full cross-vendor review without needing Codex. Less parallel offload for small tasks. |
| **Antigravity + Codex** | Neon orchestrates, builds UI, and reviews. GPT-6.3 Astra writes backend code and runs parallel tasks. Antigravity's hosted Opus 5.5 acts as backup. | Full cross-vendor review without a Claude Code subscription. |
| **Antigravity only** (Pro or Ultra) | Neon orchestrates, writes code, and builds UI. Antigravity's hosted Claude Opus 5.5 or Sonnet 5.5 handles cross-vendor review or backup coding on the same plan. | Lowest-cost single subscription that still gives you two distinct model families. |
| **Claude Code only** or **Codex only** | Runs all playbooks on your single provider and spawns fresh isolated subagents for reviews. | You keep all 60+ `pstack` playbooks, safety hooks, and token-saving effort defaults, without cross-vendor review. |

You can start with 1 or 2 providers and add more later. When you sign into another provider in T3 Code, `estack` picks it up automatically.

---

## Quick start

Nothing installs as a background service. The setup copies Markdown rules, skills, and a Python safety script into `~/.agent-stack/` and links them into your AI tools.

**macOS, Linux, and WSL2:**

```bash
git clone https://github.com/EvanSaliba2020/estack.git ~/.agent-stack
~/.agent-stack/update-pstack.sh
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/EvanSaliba2020/estack.git "$HOME\.agent-stack"
powershell -ExecutionPolicy Bypass -File "$HOME\.agent-stack\update-pstack.ps1"
```

`update-pstack` clones upstream [`backnotprop/pstack`](https://github.com/backnotprop/pstack) into `~/.agent-stack/upstream-pstack` (ignored by git) and runs the installer. Existing files in `~/.claude/`, `~/.gemini/config/`, and `~/.codex/` are backed up with a `.bak.<timestamp>` suffix before any change. On Windows, skill folders use directory junctions so Admin rights and Developer Mode are not required. If Windows blocks single-file symlinks, `install.ps1` copies those files instead; re-run `install.ps1` after editing `RULES.md` or `models.json`, or turn on Developer Mode for live links.

To verify your installation at any time, run `python3 ~/.agent-stack/scripts/doctor.py`. To remove all `estack` links and hooks cleanly without touching your other settings, run `~/.agent-stack/uninstall.sh` (macOS/Linux) or `powershell -ExecutionPolicy Bypass -File "$HOME\.agent-stack\uninstall.ps1"` (Windows).

---

## Evolves with you

AI models and coding workflows change every few months. `estack` is structured so you can upgrade it cleanly without rewriting your setup from scratch, and you approve every change before it touches disk.

- **One file controls all model choices.** Model IDs live in [`models.json`](./models.json), not scattered across rules. When a new Claude, Gemini, or GPT model releases, run `model-refresh`. It checks which models are live in T3 Code, compares coding and token-cost benchmarks, shows a before-and-after table, and updates all 3 tools only after you confirm.
- **Ecosystem checks on your schedule.** Run `stack-radar` to check new commits in upstream `pstack`, release notes for T3 Code, Claude Code, Antigravity, and Codex, and verified engineering practices. It sorts findings into Adopt Now, Test First (with `pstack`'s `/eval`), Prune, or Pass.
- **Learns from your projects and drops old rules.** Run `/reflect` after a hard task to save a workflow that worked, `/correct` to replace repeated prompt fixes with a test or hook, and `/no-prose` to delete older instructions that smarter models no longer need.
- **Full decision log.** [`EVOLUTION.md`](./EVOLUTION.md) records the date and reason for every model switch, rule deletion, and skipped trend.

---

## How it works

Putting an expensive coding model in charge of a 40-turn chat burns quota fast because every turn replays the whole conversation history. If that model hits its cap, the whole session stops.

`estack` separates the main coordinating thread from the coding workers:

```mermaid
flowchart TD
    U["You (Main T3 Code Thread)"] --> O["Orchestrator (Gemini Neon at medium)\n1M context, saves .agents/handoff.md"]

    O --> B["Backend and core systems\nClaude Opus 5.6 (medium or high)\nArchitecture, database, auth, APIs"]
    O --> W["Systems wingman\nCodex GPT-6.3 Astra (medium or high)\nSmall tasks, parallel sweeps, unstick"]
    O --> UI["UI and frontend\nFresh Gemini Neon (medium or high)\nLayouts, accessibility, browser checks"]

    B -. "Usage cap hit" .-> W
    W -. "Usage cap hit" .-> FB["Next available fallback\nAntigravity Opus 5.5, Sonnet, or Neon"]

    B --> R["Independent reviewer (different vendor)\nReal tests and /interrogate bug hunt"]
    W --> R
    UI --> R

    R --> S["Orchestrator: verify, update .agents/handoff.md, commit"]
    G["Local safety hook (hooks/safety-guard.py)\nBlocks rm -rf /, force-push to main, DROP DATABASE"] -. "Checks every shell command" .-> S
```

Three mechanisms keep token spend down and sessions reliable:

1. **Fresh worker contexts.** Opus and Codex run as short, focused `delegate_task` calls instead of long chat histories.
2. **Tuned thinking effort.** Benchmarks on Claude Opus 5.6 and Gemini 4 Neon show `medium` and `high` deliver around 97% of `xhigh` accuracy at roughly 40% to 55% lower token cost. Roles start at `medium` or `high` and only step up if a check fails.
3. **Local phase checkpoints.** After each phase, the orchestrator updates `.agents/handoff.md` (gitignored) with completed commits, active branches, and the next step. If a machine restarts or a provider goes down, open any new thread and say "Resume from `.agents/handoff.md`."

---

## Your first 5 minutes

If you are new to AI coding agents, follow these 5 steps in a fresh folder:

1. Open T3 Code in an empty folder or an existing repository.
2. Start a new thread on **Gemini Neon (medium)**, or whichever provider you have signed in.
3. Set up the repository:
   - In an empty folder, type: `Run new-project to scaffold <a short description of your app>`
   - In an existing repo, type: `Run repo-init to bootstrap this repo`
   This writes one `AGENTS.md` file at the repo root so every AI tool knows your build, lint, and test commands.
4. Build a feature or fix a bug:
   Type `/pstack:poteto-mode <your goal>` (or `/poteto-mode <your goal>` in Claude Code). The orchestrator plans the steps, delegates coding and UI work, and runs real tests before reporting done.
5. Run an adversarial review before committing:
   Type `/pstack:interrogate review this diff`. A fresh model from another vendor tries to break your changes and keeps only bugs it proves by running code.

---

## Daily cheat sheet

| Goal | What to type in your main thread |
| :--- | :--- |
| View live provider health, active roles, scorecard, and handoff status | `Run estack-status` |
| Opt a repo into fast post-edit auto-verify (`.agents/verify-fast.json`) | `python3 ~/.agent-stack/scripts/setup-verify-hook.py .` |
| View 30-day local model scorecard and failover ledger | `python3 ~/.agent-stack/scripts/telemetry.py summary` |
| Run a read-only weekly radar pre-flight digest | `python3 ~/.agent-stack/scripts/radar-digest.py` |
| Start a new project from scratch | `Run new-project to scaffold <your app idea>` |
| Onboard an existing repository | `Run repo-init to bootstrap this repo` |
| Build a feature, fix a bug, refactor, or prototype | `/pstack:poteto-mode <your goal>` (or `/poteto-mode` in Claude Code) |
| Have a different model try to break your diff | `/pstack:interrogate review this diff` |
| Compare 3 approaches side by side | `/pstack:arena <design choice>` |
| Run a security, performance, or accessibility audit | `Delegate an audit using deep-audit` |
| Resume after a restart or provider outage | `Resume from .agents/handoff.md` |
| Check if newer models beat your current roster | `Run model-refresh` |
| Check for new workflow trends and prune old rules | `Run stack-radar` |
| Verify your local installation | Run `python3 ~/.agent-stack/scripts/doctor.py` |
| Pull upstream `pstack` updates | Run `~/.agent-stack/update-pstack.sh` (macOS/Linux) or `~\.agent-stack\update-pstack.ps1` (Windows) |

---

## Under the hood

<details>
<summary><b>Active role roster and effort defaults (models.json to ACTIVE-ROLES.md)</b></summary>

| Role | Plane | Owns | Current default (2026-12-28) | Standard / hard effort |
| :--- | :--- | :--- | :--- | :--- |
| `orchestrator` | Main thread | Planning (`/poteto-mode`), `.agents/handoff.md` checkpoints, live failover, commits and PRs | `antigravity` / `gemini-4-neon` (or `Orchestrator (Neon)`) | `medium` / `high` |
| `backend_systems` | Worker | Architecture, backend APIs, database migrations, auth, core logic | `claudeAgent` / `claude-opus-5-6` | `medium` / `high` |
| `systems_wingman` | Worker | Small tasks, parallel `swarm` worktrees, unstick debugging, primary failover | `codex` / `gpt-6.3-astra` | `medium` / `high` (under 220K context) |
| `ui_visual` | Worker | Frontend UI, accessibility, `visual-parity`, browser checks (`ui-ux`) | `antigravity` / `gemini-4-neon` | `medium` / `high` |
| `review_audit` | Fresh worker | Proof-backed `/interrogate` review, tests, `arena` cross-judge, `deep-audit` | `antigravity` / `gemini-4-neon` (plus `gpt-6.3-astra` on high-risk diffs) | `high` |

[`scripts/sync-models.py`](./scripts/sync-models.py) enforces two rules every time `models.json` changes:
- `review_audit` must use a different vendor than `backend_systems`.
- No role may default to `max` or `ultra` effort.

After 2 failed attempts on the same bug, the orchestrator sends a fresh root-cause check to a different vendor before raising effort.

</details>

<details>
<summary><b>Failover ladders</b></summary>

- `orchestrator`: `antigravity/gemini-4-neon`, then `antigravity/gemini-pro-orchestrator-neon`, then `antigravity/gemini-helium`, then `claudeAgent/claude-sonnet-5-6`, then `codex/gpt-6.3-astra`.
- `backend_systems`: `claudeAgent/claude-opus-5-6`, then `codex/gpt-6.3-astra`, then `antigravity/claude-opus-5-5`, then `antigravity/gemini-4-neon`.
- `systems_wingman`: `codex/gpt-6.3-astra`, then `claudeAgent/claude-sonnet-5-6`, then `antigravity/gemini-4-neon`.
- `ui_visual`: `antigravity/gemini-4-neon`, then `antigravity/gemini-4-carbon`, then `claudeAgent/claude-sonnet-5-6`.
- `review_audit`: `antigravity/gemini-4-neon`, then `codex/gpt-6.3-astra`, then `antigravity/claude-opus-5-5`, then `claudeAgent/claude-sonnet-5-6`, then `antigravity/gemini-4-carbon`.

</details>

<details>
<summary><b>Repository layout</b></summary>

```text
~/.agent-stack/
├── models.json                 # Single source of truth for roles, effort tiers, and fallbacks
├── ACTIVE-ROLES.md             # Generated roster and exact T3 delegate_task targets
├── pstack-models.md            # Generated pstack model rules linked to all 3 tools
├── RULES.md                    # Model-agnostic global rules
├── t3-pstack-adapter.md        # T3 Code tool mappings (delegate_task, worktrees, preview_*, PRs)
├── EVOLUTION.md                # Dated log of upgrades, pruned rules, and skipped trends
├── scripts/sync-models.py      # Validates policy rules and regenerates roster files
├── scripts/doctor.py           # 1-command local health check across all 3 tools
├── scripts/render-status.py    # Generates the interactive animated estack-status dashboard (with Scorecard tab)
├── scripts/telemetry.py        # Local JSONL model scorecard and failover ledger
├── scripts/setup-verify-hook.py# Auto-detects fast repo checks and writes .agents/verify-fast.json
├── scripts/radar-digest.py     # Read-only pre-flight digest for weekly scheduled stack-radar runs
├── hooks/safety-guard.py       # PreToolUse destructive-command and secret-leak guard (all 3 tools)
├── hooks/verify-fast.py        # Opt-in per-repo PostToolUse fast auto-verify hook (all 3 tools)
├── skills/
│   ├── estack-status/          # Renders a live inline T3 Code status dashboard
│   ├── model-refresh/          # Benchmarks new models and updates models.json
│   ├── stack-radar/            # Checks upstream pstack, tool releases, and workflow trends
│   ├── new-project/            # Scaffolds a new repo with strict tooling, AGENTS.md, and T3 project scripts
│   ├── repo-init/              # Creates a single AGENTS.md and wires T3 project scripts for an existing repo
│   ├── ui-ux/                  # Frontend layout, accessibility, and browser verification
│   └── deep-audit/             # Security, performance, accessibility, and architecture audits
├── upstream-pstack/            # Verbatim MIT backnotprop/pstack (gitignored; cloned on install)
├── install.sh / install.ps1    # Idempotent installers for macOS, Linux, and Windows
├── uninstall.sh / .ps1         # Cleanly removes estack links and hooks
└── update-pstack.sh / .ps1     # Pulls upstream pstack and re-links skills
```

</details>

<details>
<summary><b>Optional weekly scheduled radar check in T3 Code</b></summary>

Paste this in a T3 Code thread to get a read-only weekly digest every Monday at 09:00 without editing any files automatically:

```text
Schedule a weekly read-only task on Mondays at 09:00 to run python3 ~/.agent-stack/scripts/radar-digest.py and stack-radar on ~/.agent-stack, and leave a short digest of upstream pstack commits, harness releases, doctor health, and telemetry signals without editing any files.
```

</details>

---

## Credits and license

- Built on [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan (`@poteto`), cloned at install time from [`backnotprop/pstack`](https://github.com/backnotprop/pstack) (MIT License).
- `estack` is licensed under the [MIT License](./LICENSE).
