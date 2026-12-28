<p align="center">
  <img src="./assets/banner.svg" alt="estack — Multi-Model Agentic Dev Stack for T3 Code" width="100%" />
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-34d399?style=flat-square" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Harnesses-Claude%20Code%20%C2%B7%20Antigravity%20%C2%B7%20Codex-6366f1?style=flat-square" alt="Claude Code, Antigravity, Codex" />
  <img src="https://img.shields.io/badge/Control%20Plane-T3%20Code-60a5fa?style=flat-square" alt="T3 Code" />
  <a href="https://github.com/backnotprop/pstack"><img src="https://img.shields.io/badge/Built%20on-verbatim%20pstack-a78bfa?style=flat-square" alt="Built on pstack" /></a>
  <img src="https://img.shields.io/badge/Platform-macOS%20%C2%B7%20Linux-475569?style=flat-square" alt="macOS and Linux" />
</p>

<p align="center">
  <a href="#-quick-install">Install</a> &nbsp;·&nbsp;
  <a href="#-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#-role-roster">Role Roster</a> &nbsp;·&nbsp;
  <a href="#-self-evolving-stack">Self-Evolving</a> &nbsp;·&nbsp;
  <a href="#-daily-cheat-sheet">Cheat Sheet</a> &nbsp;·&nbsp;
  <a href="./EVOLUTION.md">Evolution Log</a>
</p>

---

**`estack`** is a global, **model-agnostic**, **fault-tolerant** multi-model engineering stack for **T3 Code**. It pairs **Lauren Tan's verbatim [`pstack`](https://github.com/cursor/plugins/tree/main/pstack)** (60+ rigorous playbooks, principles, and anti-slop workflows) with a **Control-Plane / Worker-Plane** architecture across **Antigravity (Gemini)**, **Claude Code**, and **Codex**.

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>⚡ Never Stalls Mid-Project</h3>
      A high-headroom <b>Control Plane</b> (<code>orchestrator</code>) dispatches fresh, scoped specialist bursts. When Claude or Codex caps out mid-feature, the orchestrator stays alive and fails over live—backed by <code>.agents/handoff.md</code> checkpoints.
    </td>
    <td width="33%" valign="top">
      <h3>🎯 Always Runs the Best Models</h3>
      Zero hardcoded model names in rules or skills. One single source of truth (<code>models.json</code>) + <code>model-refresh</code> lets newly released frontier winners claim any role in 60 seconds with Pareto effort defaults.
    </td>
    <td width="33%" valign="top">
      <h3>🛡️ Rigorous &amp; Self-Evolving</h3>
      Verbatim <code>pstack</code> (<code>/poteto-mode</code>, proof-backed <code>/interrogate</code>, 3-vendor <code>/arena</code>), a <b>zero-token safety hook</b> across all 3 harnesses, and <code>stack-radar</code> to adopt real breakthroughs while pruning obsolete prose.
    </td>
  </tr>
</table>

---

## 🚀 Quick Install

Works identically on **macOS** and **Linux** (including remote Linux dev boxes over Tailscale):

```bash
git clone https://github.com/EvanSaliba2020/estack.git ~/.agent-stack
~/.agent-stack/update-pstack.sh
```

> [!NOTE]
> `update-pstack.sh` clones upstream [`backnotprop/pstack`](https://github.com/backnotprop/pstack) into `~/.agent-stack/upstream-pstack` (ignored by git) and runs `install.sh`, which generates `ACTIVE-ROLES.md` + `pstack-models.md` from `models.json` and non-destructively wires rules, skills, subagents, and safety hooks into **Antigravity** (`~/.gemini/config/`), **Claude Code** (`~/.claude/`), and **Codex** (`~/.codex/`). Existing config files are backed up with a `.bak.<timestamp>` suffix before any edit.

---

## 🧭 Architecture

Open your main T3 Code thread on the **`orchestrator`** model (`Gemini Neon` at `medium`, or `Orchestrator (Neon)`), and let it coordinate short-lived, auto-failing-over specialists:

```mermaid
flowchart TD
    U["You · T3 Code Main Thread"] --> O["Control Plane: orchestrator\n(1M ctx · high headroom · writes .agents/handoff.md)"]

    O --> B["backend_systems\nClaude Opus 5.6 (med/high)\nCore arch · DB · Auth · APIs"]
    O --> W["systems_wingman\nCodex GPT-6.3 Astra (med/high)\nSmall tasks · Swarm · Unstick"]
    O --> UI["ui_visual\nFresh Gemini Neon (med/high)\nUI/UX · visual-parity · preview_*"]

    B -. "Quota cap? Live failover" .-> W
    W -. "Quota cap? Live failover" .-> FB["Fallback Ladder\n(Antigravity Opus 5.5 → Sonnet → Neon)"]

    B --> R["review_audit (Always Fresh · Cross-Vendor)\n/interrogate (proof-backed bugs only) · Tests · deep-audit"]
    W --> R
    UI --> R

    R --> S["Orchestrator: Verify · Update .agents/handoff.md · Ship PR"]
    G["Zero-Token PreToolUse Hook\nhooks/safety-guard.py (Antigravity + Claude + Codex)"] -. "Guards every shell command" .-> S
```

> [!TIP]
> **Why Control Plane + Worker Plane stretches quotas 3–5×:** Expensive flagship coders (`claude-opus-5-6`, `gpt-6.3-astra`) never pay the multi-turn history tax of a 40-turn main thread—every `delegate_task` starts with a fresh, tight context and pointer-only brief.

---

## 🧩 Role Roster

Roles stay fixed while models upgrade underneath them via [`models.json`](./models.json) → [`ACTIVE-ROLES.md`](./ACTIVE-ROLES.md):

| Role | Plane | Owns | Current Winner *(2026-12-28)* | Default → Hard |
| :--- | :--- | :--- | :--- | :--- |
| **`orchestrator`** | Control *(Main)* | Planning (`/poteto-mode`), `.agents/handoff.md` checkpoints, live failover, synthesis, PRs | `antigravity` / `gemini-4-neon` *(or `Orchestrator (Neon)`)* | `medium` → `high` |
| **`backend_systems`** | Worker | Core architecture, backend APIs, DB/migrations, auth, complex systems | `claudeAgent` / `claude-opus-5-6` | `medium` → `high` |
| **`systems_wingman`** | Worker | Small-task offload, parallel `swarm` worktrees, cross-vendor unstick debugging, #1 failover | `codex` / `gpt-6.3-astra` | `medium` → `high` (`<220K` ctx) |
| **`ui_visual`** | Worker | Frontend UI/UX, design systems, `visual-parity`, T3 browser checks (`ui-ux`) | `antigravity` / `gemini-4-neon` | `medium` → `high` |
| **`review_audit`** | Worker *(Fresh)* | Proof-backed `/interrogate` review, tests, `arena` cross-judge, `deep-audit` | `antigravity` / `gemini-4-neon` *(+ `gpt-6.3-astra` on high-risk diffs)* | `high` |

> [!IMPORTANT]
> **Enforced invariants** (checked automatically by [`scripts/sync-models.py`](./scripts/sync-models.py)):
> 1. **Cross-vendor review:** `review_audit` can never share a vendor with `backend_systems`.
> 2. **No `max`/`ultra` defaults:** Every role starts at its Pareto cost-vs-intelligence knee (~40–55% lower token burn vs `xhigh`).
> 3. **Cross-vendor unstick rule:** After 2 failed fix attempts on the same gate (`Attack the Premise`), bounce a fresh root-cause hunt to a different vendor before escalating effort.

<details>
<summary><b>View live failover ladders &amp; full repository layout</b></summary>

### Live Failover Ladders
- **`orchestrator`**: `antigravity/gemini-4-neon` → `antigravity/gemini-pro-orchestrator-neon` → `antigravity/gemini-helium` → `claudeAgent/claude-sonnet-5-6` → `codex/gpt-6.3-astra`
- **`backend_systems`**: `claudeAgent/claude-opus-5-6` → `codex/gpt-6.3-astra` → `antigravity/claude-opus-5-5` → `antigravity/gemini-4-neon`
- **`systems_wingman`**: `codex/gpt-6.3-astra` → `claudeAgent/claude-sonnet-5-6` → `antigravity/gemini-4-neon`
- **`ui_visual`**: `antigravity/gemini-4-neon` → `antigravity/gemini-4-carbon` → `claudeAgent/claude-sonnet-5-6`
- **`review_audit`**: `antigravity/gemini-4-neon` → `codex/gpt-6.3-astra` → `antigravity/claude-opus-5-5` → `claudeAgent/claude-sonnet-5-6` → `antigravity/gemini-4-carbon`

### Repository Layout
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
├── install.sh                  # Non-destructive, idempotent 3-harness installer
└── update-pstack.sh            # Fast-forwards upstream pstack & re-links skills
```

</details>

---

## 🔄 Self-Evolving Stack

`estack` is built to stay sharp as models and agentic workflows evolve—without accumulating stale prompt bloat:

| Workflow | Command / Trigger | What It Does |
| :--- | :--- | :--- |
| **Re-rank frontier models** | *"Run `model-refresh`"* | Runs `orchestrator_capabilities(refresh: true)`, benchmarks new releases + effort curves, renders a comparison chart, and updates `models.json` + all 3 harnesses on approval. |
| **Track agentic trends** | *"Run `stack-radar`"* | Checks new `upstream-pstack` commits, Claude/Antigravity/Codex/T3 releases, and high-signal engineering trends; triages **Adopt / Test via `/eval` / Prune / Pass** and logs to [`EVOLUTION.md`](./EVOLUTION.md). |
| **Pull upstream `pstack`** | `~/.agent-stack/update-pstack.sh` | Fast-forwards Lauren Tan's latest playbooks/principles and links any new skills automatically. |
| **Prune obsolete rules** | *"`/pstack:no-prose`"* & *"`/pstack:correct`"* | Deletes hand-holding rules that smarter models outgrow and promotes repeated guardrails into deterministic hooks/scripts. |

<details>
<summary><b>Optional: Automate a monthly read-only radar in T3 Code</b></summary>

Paste this once in any T3 Code thread to set up a hands-off monthly digest:

```text
Schedule a monthly read-only task on the 1st at 10am to run `model-refresh` and `stack-radar` on ~/.agent-stack and leave a concise digest of new models, upstream pstack commits, and proposed upgrades without editing any files.
```

</details>

---

## 📋 Daily Cheat Sheet

From your **`orchestrator`** thread in T3 Code:

| Goal | What to Type |
| :--- | :--- |
| **Brand-new project from scratch** | *"Run `new-project` to scaffold \<your app idea\>."* |
| **Onboard an existing repo** | *"Run `repo-init` to bootstrap this repo."* |
| **Feature, bug fix, refactor, perf hillclimb, or prototype** | *"`/pstack:poteto-mode` \<your goal\>"* *(or `/poteto-mode` in Claude Code)* |
| **Proof-backed adversarial review** | *"`/pstack:interrogate` review this diff."* |
| **3-vendor architecture bakeoff** | *"`/pstack:arena` \<design choice\>."* |
| **Deep security / perf / a11y audit** | *"Delegate an audit using `deep-audit`."* |
| **Resume after restart or outage** | *"Resume from `.agents/handoff.md`."* |
| **Check for stronger models & new trends** | *"Run `model-refresh` and `stack-radar`."* |

---

## 🙏 Credits & License

- Built on top of **[`pstack`](https://github.com/cursor/plugins/tree/main/pstack)** by **Lauren Tan (`@poteto`)**, pulled verbatim at install time from **[`backnotprop/pstack`](https://github.com/backnotprop/pstack)** (MIT License).
- `estack` is released under the **[MIT License](./LICENSE)**.
