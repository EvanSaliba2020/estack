<p align="center">
  <img src="./assets/banner.svg" alt="estack — A Multi-Model AI Dev Stack That Evolves With You" width="100%" />
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-34d399?style=flat-square" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Works%20With-Antigravity%20%C2%B7%20Claude%20Code%20%C2%B7%20Codex-6366f1?style=flat-square" alt="Antigravity, Claude Code, Codex" />
  <img src="https://img.shields.io/badge/Built%20For-T3%20Code-60a5fa?style=flat-square" alt="T3 Code" />
  <a href="https://github.com/backnotprop/pstack"><img src="https://img.shields.io/badge/Powered%20by-verbatim%20pstack-a78bfa?style=flat-square" alt="Built on pstack" /></a>
  <img src="https://img.shields.io/badge/Platform-macOS%20%C2%B7%20Linux%20%C2%B7%20Windows-475569?style=flat-square" alt="macOS, Linux, and Windows" />
</p>

<p align="center">
  <a href="#-requirements--alternatives">Requirements</a> &nbsp;·&nbsp;
  <a href="#-quick-start-2-commands">Quick Start</a> &nbsp;·&nbsp;
  <a href="#-evolves-with-you-and-youre-in-control">Evolves With You</a> &nbsp;·&nbsp;
  <a href="#-how-it-works">How It Works</a> &nbsp;·&nbsp;
  <a href="#-your-first-5-minutes">First 5 Minutes</a> &nbsp;·&nbsp;
  <a href="#-daily-cheat-sheet">Cheat Sheet</a>
</p>

---

**New to AI-assisted development and overwhelmed by prompts, models, and agent tools?**

**`estack`** turns your AI coding tools into one calm, organized engineering team—**set up once, works globally across every project you build.** It wraps **Lauren Tan's verbatim [`pstack`](https://github.com/cursor/plugins/tree/main/pstack)** (battle-tested engineering habits that stop AI from writing sloppy, unverified code) in a clean, beginner-friendly setup for **T3 Code**.

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🌱 Evolves With You</h3>
      AI moves fast. <code>estack</code> checks for stronger models and better practices on your schedule—<b>always asking your permission first</b> so you stay 100% in control of how your stack grows.
    </td>
    <td width="33%" valign="top">
      <h3>⚡ Never Gets Stuck Mid-Project</h3>
      A high-headroom <b>Orchestrator</b> runs your main chat and dispatches specialists for coding, UI, and reviews. If one provider hits its usage cap, it switches to your next available model automatically.
    </td>
    <td width="33%" valign="top">
      <h3>🛡️ Safe &amp; Honest by Default</h3>
      Separate models write and review your code (so no AI grades its own homework), every change must be proven by real tests, and a built-in safety hook blocks catastrophic terminal commands.
    </td>
  </tr>
</table>

---

## 📦 Requirements & Alternatives

Let's be completely transparent about what you need—and how to use `estack` even if you only have **one or two** AI subscriptions.

### Basic Setup
- **macOS, Linux, or Windows** (native PowerShell or WSL2) with `git` and `python3` / `python`
- **[T3 Code](https://t3.codes)** (recommended control plane that lets different AI providers collaborate in one thread—standalone Claude Code, Antigravity, or Codex CLIs also work)

### Recommended Full Setup (Best Experience)
`estack` shines brightest when all **3 frontier providers** are signed in inside T3 Code so each model does what it's best at and backs up the others:
1. **Gemini Neon** via **Antigravity** — Always-on orchestrator (1M context, high headroom), UI/UX, and independent code reviewer
2. **Claude Opus 5.6** via **Claude Code** — Primary backend, database, and complex systems coder
3. **GPT-6.3 Astra** via **Codex** — Fast small-task wingman, parallel worker, #1 live backup when Claude caps out, and high-risk second reviewer

### Don't Have All 3? Pick the Setup You Have!
**You don't have to edit a single config file.** `estack` checks which providers are signed in at runtime and automatically routes around anything unavailable:

| What You Have | How `estack` Adapts Automatically | What You Gain / Trade Off |
| :--- | :--- | :--- |
| **All 3** *(Neon + Opus + Astra)* | Full setup: Neon orchestrates & handles UI/review, Opus leads core backend, Astra handles small tasks, parallel swarms & #1 live failover. | Best quality, lowest chance of stalling, maximum quota stretch. |
| **2 Providers: Antigravity + Claude Code** *(No Codex)* | Neon orchestrates, handles UI/UX & reviews; Claude Opus leads backend; Antigravity's hosted Claude Opus 5.5 acts as backup. | Full cross-vendor review & strong full-stack flow; slightly less parallel offload. |
| **2 Providers: Antigravity + Codex** *(No Claude Code)* | Neon orchestrates, handles UI/UX & reviews; GPT-6.3 Astra leads backend & parallel tasks; Antigravity's Opus 5.5 acts as backup. | Full cross-vendor review & fast execution without needing a Claude Code plan. |
| **Antigravity Only** *(Paid Pro / Ultra)* | Neon orchestrates, builds UI, and handles coding; Antigravity's hosted **Claude Opus 5.5 / Sonnet 5.5** gives you cross-vendor coding or review on the same plan! | Cheapest single-subscription way to still get multi-model checks. |
| **Claude Code Only** *(or **Codex Only**)* | Runs all playbooks on your single provider (`opus`/`sonnet` or `gpt-6.3-astra`), using fresh isolated subagents for reviews. | You still get all 60+ `pstack` workflows, safety hooks, and token-saving effort defaults—just without cross-vendor review. |

> [!TIP]
> **Start small!** Many developers begin with just **1 or 2 providers**, learn the workflow, and sign into the others later. The moment you sign into a new provider in T3 Code, `estack` detects and uses it automatically.

---

## 🚀 Quick Start (2 Commands)

Nothing gets installed as a background service—this just places plain Markdown playbooks, a tiny cross-platform safety script, and links into `~/.agent-stack/` so every repo you open automatically gets the stack.

**macOS / Linux / WSL2:**
```bash
git clone https://github.com/EvanSaliba2020/estack.git ~/.agent-stack
~/.agent-stack/update-pstack.sh
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/EvanSaliba2020/estack.git "$HOME\.agent-stack"
powershell -ExecutionPolicy Bypass -File "$HOME\.agent-stack\update-pstack.ps1"
```

> [!NOTE]
> **Safe & reversible on every OS:** Existing `~/.claude/CLAUDE.md`, `~/.gemini/config/`, or `~/.codex/` configs are backed up with a timestamped `.bak` suffix before any edit. On Windows, skill folders use **directory junctions** (no Admin or Developer Mode required); if Windows blocks single-file symlinks, `install.ps1` falls back cleanly to copies (just re-run `install.ps1` after editing `RULES.md` or `models.json`, or enable Windows Developer Mode for live symlinks).

---

## 🌱 Evolves With You (And You're In Control)

Most AI setups go stale in two months—or turn into a messy pile of conflicting prompts. **`estack` is built to grow alongside both you and the AI ecosystem, with you always in the driver's seat:**

- **You approve every change:** `estack` **never** silently swaps your models or rewrites your rules behind your back. It researches, shows you a clear **Before → After** comparison, and waits for your "yes."
- **Swaps in better models in 60 seconds (`model-refresh`):** Model names aren't hardcoded across your rules—they live in one file ([`models.json`](./models.json)). When a new Claude, Gemini, or GPT drops, say *"Run `model-refresh`"* to benchmark it, see a visual comparison chart, and promote it across all your tools if it actually wins.
- **Tracks new AI engineering trends (`stack-radar`):** Say *"Run `stack-radar`"* (or schedule a hands-off monthly check) to see what's new in upstream `pstack`, Claude Code, Antigravity, Codex, and T3 Code—neatly sorted into **Adopt Now**, **Test First**, **Prune**, or **Pass**.
- **Learns from *your* habits—and deletes old baggage:** As you build real projects, use `/reflect` to turn workflows you liked into reusable skills, `/correct` to fix recurring AI mistakes permanently, and `/no-prose` to **delete** old hand-holding rules that smarter models no longer need.
- **Full transparency in [`EVOLUTION.md`](./EVOLUTION.md):** Every upgrade, model switch, and rejected trend is logged with the date and reason—so you always know *why* your stack works the way it does.

---

## 🧭 How It Works

Instead of making one expensive model do everything in one giant chat (which burns through your usage limits fast and dies mid-feature), `estack` splits work into a **Control Plane** (your main chat) and a **Worker Plane** (fresh, focused helpers):

```mermaid
flowchart TD
    U["You · Main T3 Code Thread"] --> O["Orchestrator (Main Thread)\nGemini Neon (medium) · 1M context · Saves .agents/handoff.md"]

    O --> B["Backend & Core Systems\nClaude Opus 5.6 (med/high)\nArchitecture · DB · Auth · APIs"]
    O --> W["Systems Wingman\nCodex GPT-6.3 Astra (med/high)\nSmall tasks · Parallel sweeps"]
    O --> UI["UI & Visual Craft\nFresh Gemini Neon (med/high)\nFrontend · Accessibility · Browser check"]

    B -. "Hit usage cap? Auto-switches live" .-> W
    W -. "Hit usage cap? Auto-switches live" .-> FB["Next Available Fallback\n(Antigravity Opus 5.5 → Sonnet → Neon)"]

    B --> R["Independent Reviewer (Different Vendor)\nReal tests · /interrogate (only proven bugs count)"]
    W --> R
    UI --> R

    R --> S["Orchestrator: Verify · Save Checkpoint · Commit / PR"]
    G["Built-In Safety Hook (hooks/safety-guard.py)\nBlocks rm -rf /, force-push to main, DROP DATABASE"] -. "Protects every shell command" .-> S
```

### Why This Design Saves So Much Usage & Headache
1. **Fresh workers = 3–5× longer quotas:** Expensive coding models (`Opus 5.6`, `GPT-6.3 Astra`) run as short, focused tasks instead of re-reading 40 turns of chat history every message.
2. **Smart default thinking levels:** Every model starts at its best **quality-per-token** setting (`medium` for routine features/UI, `high` for tough bugs & reviews)—cutting wasted thinking tokens by ~40–55% while keeping ~97% of peak accuracy, and only stepping up if a task actually gets stuck.
3. **Crash-proof checkpoints (`.agents/handoff.md`):** After every completed phase, your orchestrator saves a short local checkpoint (gitignored). Even if your laptop restarts or a provider goes down, open any new thread and say *"Resume from `.agents/handoff.md`"* to pick up in 10 seconds.

---

## 👋 Your First 5 Minutes

Never used a multi-agent workflow before? Here is literally all you need to try it:

1. **Open T3 Code** and pick an empty folder (or an existing project).
2. **Start a new thread on `Gemini Neon (Medium)`** (or whatever model you have signed in).
3. **Bootstrap the project:**
   - **Empty folder (brand-new app):** Type `Run new-project to scaffold a <brief idea of what you want to build>`
   - **Existing codebase:** Type `Run repo-init to bootstrap this repo`
   *(This creates one clean `AGENTS.md` file at your repo root so every AI tool understands your stack and test commands.)*
4. **Build your first feature rigorously:**
   - Type `/pstack:poteto-mode add <feature or bug fix>` *(or `/poteto-mode` if you're on Claude Code)*.
   - Watch the orchestrator plan the work, delegate backend/UI/tests, and verify with real command output before saying "done."
5. **Run a cross-model bug hunt before shipping:**
   - Type `/pstack:interrogate review this diff` — a separate AI model tries to break your code and only reports bugs it can actually prove by running code.

---

## 📋 Daily Cheat Sheet

| What You Want to Do | What to Type in Your Main Thread |
| :--- | :--- |
| **Start a brand-new project from scratch** | *"Run `new-project` to scaffold \<your app idea\>."* |
| **Onboard an existing project** | *"Run `repo-init` to bootstrap this repo."* |
| **Build a feature, fix a bug, refactor, or prototype** | *"`/pstack:poteto-mode` \<your goal\>"* *(or `/poteto-mode` in Claude Code)* |
| **Have another AI try to break your code** | *"`/pstack:interrogate` review this diff."* |
| **Compare 3 different approaches side-by-side** | *"`/pstack:arena` \<design choice\>."* |
| **Run a security, performance, or accessibility audit** | *"Delegate an audit using `deep-audit`."* |
| **Pick up after a restart or provider outage** | *"Resume from `.agents/handoff.md`."* |
| **Check if newer models beat your current ones** | *"Run `model-refresh`."* |
| **Check for new AI dev trends & prune old rules** | *"Run `stack-radar`."* |
| **Pull the latest upstream `pstack` updates** | Run `~/.agent-stack/update-pstack.sh` *(macOS/Linux)* or `~\.agent-stack\update-pstack.ps1` *(Windows)* |

---

## 🔍 Under the Hood (Detailed Reference)

Click any section below to inspect the exact role table, failover chains, repository layout, or automated monthly radar setup:

<details>
<summary><b>Active Role Roster &amp; Effort Defaults (models.json → ACTIVE-ROLES.md)</b></summary>

| Role | Plane | Owns | Current Winner *(2026-12-28)* | Default → Hard |
| :--- | :--- | :--- | :--- | :--- |
| **`orchestrator`** | Control *(Main)* | Planning (`/poteto-mode`), `.agents/handoff.md` checkpoints, live failover, synthesis, PRs | `antigravity` / `gemini-4-neon` *(or `Orchestrator (Neon)`)* | `medium` → `high` |
| **`backend_systems`** | Worker | Core architecture, backend APIs, DB/migrations, auth, complex systems | `claudeAgent` / `claude-opus-5-6` | `medium` → `high` |
| **`systems_wingman`** | Worker | Small-task offload, parallel `swarm` worktrees, cross-vendor unstick debugging, #1 failover | `codex` / `gpt-6.3-astra` | `medium` → `high` (`<220K` ctx) |
| **`ui_visual`** | Worker | Frontend UI/UX, design systems, `visual-parity`, T3 browser checks (`ui-ux`) | `antigravity` / `gemini-4-neon` | `medium` → `high` |
| **`review_audit`** | Worker *(Fresh)* | Proof-backed `/interrogate` review, tests, `arena` cross-judge, `deep-audit` | `antigravity` / `gemini-4-neon` *(+ `gpt-6.3-astra` on high-risk diffs)* | `high` |

**Automatic policy guards enforced by [`scripts/sync-models.py`](./scripts/sync-models.py):**
- `review_audit` can never share a vendor with `backend_systems`.
- No role can default to `max` or `ultra` effort.
- **Cross-vendor unstick rule:** After 2 failed fix attempts on the same bug/gate, bounce a fresh root-cause hunt to a different vendor before escalating effort.

</details>

<details>
<summary><b>Live Failover Ladders (What Happens When a Provider Caps Out)</b></summary>

- **`orchestrator`**: `antigravity/gemini-4-neon` → `antigravity/gemini-pro-orchestrator-neon` → `antigravity/gemini-helium` → `claudeAgent/claude-sonnet-5-6` → `codex/gpt-6.3-astra`
- **`backend_systems`**: `claudeAgent/claude-opus-5-6` → `codex/gpt-6.3-astra` → `antigravity/claude-opus-5-5` → `antigravity/gemini-4-neon`
- **`systems_wingman`**: `codex/gpt-6.3-astra` → `claudeAgent/claude-sonnet-5-6` → `antigravity/gemini-4-neon`
- **`ui_visual`**: `antigravity/gemini-4-neon` → `antigravity/gemini-4-carbon` → `claudeAgent/claude-sonnet-5-6`
- **`review_audit`**: `antigravity/gemini-4-neon` → `codex/gpt-6.3-astra` → `antigravity/claude-opus-5-5` → `claudeAgent/claude-sonnet-5-6` → `antigravity/gemini-4-carbon`

</details>

<details>
<summary><b>Full Repository Layout</b></summary>

```text
~/.agent-stack/
├── models.json                 # Single source of truth for all 5 roles, effort tiers & failover ladders
├── ACTIVE-ROLES.md             # Auto-generated live roster & exact T3 delegate_task target map
├── pstack-models.md            # Auto-generated pstack model rules (linked to Claude, Antigravity & Codex)
├── RULES.md                    # Model-agnostic global engineering rules
├── t3-pstack-adapter.md        # T3 Code bridge (delegate_task, worktrees, preview_*, html_preview, PRs)
├── EVOLUTION.md                # Dated decision log of upgrades, pruned rules & rejected trends
├── scripts/sync-models.py      # Invariant validator & generator for ACTIVE-ROLES.md + pstack-models.md
├── hooks/safety-guard.py       # Zero-token PreToolUse catastrophic-command guard (all 3 harnesses)
├── skills/
│   ├── model-refresh/          # Benchmarks newly released models & updates models.json
│   ├── stack-radar/            # Tracks upstream pstack, harness releases & agentic trends + prunes prose
│   ├── new-project/            # Greenfield 0 -> verified walking skeleton with AGENTS.md
│   ├── repo-init/              # Existing repo onboarding -> single canonical AGENTS.md
│   ├── ui-ux/                  # Frontend craft, design systems & T3 browser verification
│   └── deep-audit/             # Security, performance, a11y & architecture audits with charts
├── upstream-pstack/            # Verbatim MIT backnotprop/pstack (gitignored; synced via update-pstack.sh)
├── install.sh / install.ps1    # Non-destructive, idempotent 3-harness installers (macOS/Linux + Windows)
└── update-pstack.sh / .ps1     # Fast-forwards upstream pstack & re-links skills
```

</details>

<details>
<summary><b>Optional: Set Up a Monthly Hands-Off Radar Digest in T3 Code</b></summary>

Paste this once in T3 Code so your stack checks for new models and trends automatically on the 1st of every month (read-only—never edits anything until you say yes):

```text
Schedule a monthly read-only task on the 1st at 10am to run `model-refresh` and `stack-radar` on ~/.agent-stack and leave a concise digest of new models, upstream pstack commits, and proposed upgrades without editing any files.
```

</details>

---

## 🙏 Credits & License

- Built on top of **[`pstack`](https://github.com/cursor/plugins/tree/main/pstack)** by **Lauren Tan (`@poteto`)**, pulled verbatim at install time from **[`backnotprop/pstack`](https://github.com/backnotprop/pstack)** (MIT License).
- `estack` is released under the **[MIT License](./LICENSE)**—fork it, customize `models.json` and `RULES.md`, and make it yours.
