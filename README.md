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

It combines Lauren Tan's verbatim [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) playbooks with a role-based setup across Antigravity (Gemini), Claude Code, and Codex. The active thread can delegate scoped work, verify it locally and save a handoff. A Python resolver selects eligible models. T3 and the coordinating agent handle dispatch and retries.

## Requirements and alternatives

Use Git, Python 3.9 or newer and macOS, Linux, WSL2 or Windows PowerShell. The Unix scripts use `python3`. T3 Code provides cross-provider delegation. Standalone tools can use the installed rules, skills and hooks.

| Permitted providers | What to expect |
| :--- | :--- |
| All three | Gemini Neon plans and reviews code changes, nothing else, to save its quota. Claude Opus handles core backend and UI work. Codex handles scoped work. Review selection depends on the actual author. |
| Any two | The resolver filters candidates by provider and model. Two providers can share a model vendor. |
| Codex only | Astra can plan, implement UI and backend changes, and run checks. A fresh same-vendor pass must be identified as such. |
| Claude Code only | The available Claude models can cover implementation. The same review limitation applies. |
| Antigravity only | Independent review depends on the availability of models from different vendors. |

To restrict a task, say “Use only Codex, including retries and reviews.” This leaves saved defaults unchanged. A provider listed as enabled can still be out of quota.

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

`update-pstack` clones [upstream pstack](https://github.com/backnotprop/pstack) into the ignored `upstream-pstack` directory. The [installer](./scripts/manage.py) registers links, rule imports and hooks. It records managed links in `~/.agents/estack-links.json`, backs up changed settings and retains displaced links as `.bak.estack` until removal. If a separate source checkout drops a previously copied skill, the next install moves it to a timestamped backup under `~/.agent-stack/.agents/`. Windows can use directory junctions and file copies. Re-run installation after updates to refresh copies and embedded rules.

Run `python3 ~/.agent-stack/scripts/doctor.py` for checks or add `--json` for the report consumed by the dashboard and digest. To remove the managed entries, use `~/.agent-stack/uninstall.sh` or `powershell -ExecutionPolicy Bypass -File "$HOME\.agent-stack\uninstall.ps1"`. The checkout stays in place.

---

## Evolves with you

[models.json](./models.json) holds the role priorities. Run `model-refresh` to evaluate changes. [sync-models.py](./scripts/sync-models.py) validates the entries and renders both generated files before replacing them. It restores previous output on a failed replacement. Doctor compares both files with the registry. The saved model of an existing T3 project is a separate setting.

Use `stack-radar` to check upstream updates and [EVOLUTION.md](./EVOLUTION.md) for decisions. The default digest fetches Git metadata without applying changes. Use `--skip-fetch` for cached results. Missing history or a fetch failure leaves freshness unknown.

---

## How it works

Each role has an ordered list of candidates. [route.py](./scripts/route.py) filters it by enabled providers, permitted models, exclusions and previous attempts. The agent passes any partial work to the next worker. If no permitted worker remains, the agent saves a checkpoint.

```mermaid
flowchart TD
    U["You (Main T3 Code Thread)"] --> O["Orchestrator (Gemini Neon at medium)\nsaves .agents/handoff.md"]

    O --> B["Backend and core systems\nClaude Opus 5.6 (xhigh)\nArchitecture, database, auth, APIs"]
    O --> W["Systems wingman\nCodex GPT-6.3 Astra (xhigh)\nSmall tasks, parallel sweeps, unstick"]
    O --> UI["UI and frontend\nClaude Opus 5.6 (xhigh)\nLayouts, accessibility, browser checks"]

    B -. "Usage cap hit" .-> W
    W -. "Usage cap hit" .-> FB["Next permitted candidate or checkpoint"]

    B --> R["Independent review when available\nGemini Neon for non-Google authors\nReal tests and /interrogate bug hunt"]
    W --> R
    UI --> R

    R --> S["Orchestrator: verify, update .agents/handoff.md, commit"]
    G["Local safety hook (hooks/safety-guard.py)\nBlocks rm -rf /, force-push to main, DROP DATABASE"] -. "Checks matching tool events" .-> S
```

### Check a route without calling a model

```sh
python3 ~/.agent-stack/scripts/route.py ui_visual --providers codex --models codex/gpt-6.3-astra
python3 ~/.agent-stack/scripts/route.py review_audit --providers codex --author codex/gpt-6.3-astra --allow-same-vendor
```

For reviews, supply the actual `--author provider/model`. Use `--high-risk` to request two distinct reviewer vendors. The result reports missing seats. A same-vendor second pass requires an explicit opt-in. For retries, supply `--attempted` and `--exclude` as comma-separated lists. See the [T3 adapter](./t3-pstack-adapter.md) for examples and outcome logging.

### What verification covers

The opt-in hook reads changed paths including Codex patches and runs matching checks once per repo. Checks share a deadline of at most 15 seconds. Missing or empty checks are skipped. Malformed settings are errors. Run `python3 ~/.agent-stack/hooks/verify-fast.py --run-all .` to inspect a project. Keep running the project’s acceptance tests.

### What the scorecard measures

The scorecard covers explicitly recorded attempts. Only verified successful outcomes count as passes. Cancelled and unknown attempts stay separate. The CLI, dashboard and digest use `ESTACK_TELEMETRY_FILE` when set. Use separate ledgers for independent experiments. Neither the scorecard nor model benchmarks establish end-to-end savings.

To compare workflows, start both from the same commit with the same prompt, permitted models, acceptance tests and budget. Record human corrections and usage for all attempts, including reviews. Alternate the order on the next task. Report incomplete runs as well as successes.

Save progress in `.agents/handoff.md` after each phase. A new thread can resume from the last saved checkpoint. Confirm the project ignores this file.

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
   Type `/pstack:interrogate review this diff`. Request an independent reviewer when available. Keep findings verified by running checks.

---

## Daily cheat sheet

| Goal | What to type in your main thread |
| :--- | :--- |
| View reported provider availability, active roles, scorecard, and handoff status | `Run estack-status` |
| Opt a repo into fast post-edit auto-verify (`.agents/verify-fast.json`) | `python3 ~/.agent-stack/scripts/setup-verify-hook.py .` |
| View 30-day local model scorecard and failover ledger | `python3 ~/.agent-stack/scripts/telemetry.py summary` |
| Inspect the cached weekly radar digest | `python3 ~/.agent-stack/scripts/radar-digest.py --skip-fetch` |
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
<summary><b>Active roles and fallbacks</b></summary>

See the [generated role roster](./ACTIVE-ROLES.md) for targets, effort levels and ordered fallbacks. The role validator checks every configured default and hard effort. A new routing decision also checks the actual author, retry history and current exclusions.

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
├── scripts/route.py            # Selects permitted targets and independent reviewers
├── scripts/roster.py           # Validates and generates both model files
├── scripts/manage.py           # Shared install and removal
├── scripts/wiring.py           # Expected links, imports and hook registrations
├── assets/status.html          # Interactive dashboard template
├── tests/                      # Standard-library regression tests
├── scripts/doctor.py           # 1-command local health check across all 3 tools
├── scripts/render-status.py    # Generates the interactive animated estack-status dashboard (with Scorecard tab)
├── scripts/telemetry.py        # Local JSONL model scorecard and failover ledger
├── scripts/setup-verify-hook.py# Auto-detects fast repo checks and writes .agents/verify-fast.json
├── scripts/radar-digest.py     # Upstream and local health digest for weekly scheduled stack-radar runs
├── hooks/safety-guard.py       # PreToolUse destructive-command and secret-leak guard (all 3 tools)
├── hooks/verify-fast.py        # Per-repo PostToolUse fast auto-verify hook (all 3 tools)
├── hooks/prompt-router.py      # Zero-token prompt-to-workflow auto-router (PreInvocation / UserPromptSubmit)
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

Paste this in a T3 Code thread to get a weekly digest on Mondays at 09:00 using cached Git history:

```text
Schedule a weekly read-only task on Mondays at 09:00 to run python3 ~/.agent-stack/scripts/radar-digest.py --skip-fetch and stack-radar in cached Git mode on ~/.agent-stack, and leave a short digest of upstream pstack commits, harness releases, doctor health, and telemetry signals without editing any files.
```

</details>

---

## Development checks

After installing upstream pstack, run `python3 -B -m unittest discover -s tests -v` in this checkout. Integration tests use temporary home directories and ledgers. The provider tests simulate decisions without sending prompts.

## Credits and license

- Built on [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan (`@poteto`), cloned at install time from [`backnotprop/pstack`](https://github.com/backnotprop/pstack) (MIT License).
- `estack` is licensed under the [MIT License](./LICENSE).
