# `estack` Evolution & Decision Log (`EVOLUTION.md`)

Tracks dated architectural upgrades, pruned rules, and trends evaluated via `model-refresh` and `stack-radar` so `estack` keeps improving without bloating or re-litigating old choices.

---

## 2026-12-31 · Gemini Neon Limited to Orchestration and Code Change Review

### Adopted
- **Neon roster limit (`models.json`, `roster.py`, `tests/test_route.py`)**: Gemini quota is finite, so `gemini-4-neon` stays only in `orchestrator` and `review_audit`. Claude Opus is now primary for `ui_visual` and writes `judgment and prose`; Gemini Carbon is the last UI fallback.
- **Thinner Gemini main thread (`RULES.md`, `t3-pstack-adapter.md`, `skills/deep-audit/SKILL.md`)**: A Gemini main thread delegates all writing, including tiny fixes, and deep audits exclude Neon.

---

## 2026-12-30 · Always Use Claude Opus (No Claude Sonnet Fallbacks)

### Adopted
- **No Claude Sonnet defaults (`models.json`, `scripts/roster.py`, `ACTIVE-ROLES.md`, `skills/model-refresh/SKILL.md`, `tests/test_route.py`)**: Replaced all `claudeAgent/claude-sonnet-5-6` fallback slots (`orchestrator`, `systems_wingman`, `ui_visual`, `review_audit`) with `claudeAgent/claude-opus-5-6` (`xhigh`) and enforced `neverDefaultClaudeSonnet: true` in `roster.validate_config` so model switching and future refreshes never default to Claude Sonnet.

---

## 2026-12-29 · Control-Plane Discipline & Same-Model Delegation Guard

### Adopted
- **No main-thread scaffold/build shortcut (`RULES.md`, `t3-pstack-adapter.md`, `skills/new-project/SKILL.md`, `hooks/prompt-router.py`)**: Explicitly keep the main thread in the control plane (plan, route, integrate, verify) and require immediate fan-out via `scripts/route.py` + `delegate_task` for Phase 1 greenfield scaffolds and multi-file builds, reserving direct main-thread edits for tiny 1–2 file fixes, integration glue, or explicit solo/single-provider work.
- **Anti-shortcut rule for same-model roles (`RULES.md`, `t3-pstack-adapter.md`, `skills/ui-ux/SKILL.md`)**: Clarified that when a specialist role such as `ui_visual` or `review_audit` resolves to the same model as the orchestrator (`antigravity/gemini-4-neon`), it must still be delegated to a fresh, scoped worker for clean context, file ownership, and parallel fan-out alongside `backend_systems` / `systems_wingman`.
- **Higher default thinking levels (`models.json`, `ACTIVE-ROLES.md`, `pstack-models.md`)**: Set all `claudeAgent` (`effort`) and `codex` (`reasoningEffort`) dispatches to `xhigh` (and Antigravity-hosted `claude-opus-5-5` to its highest supported `high`), and set Gemini `ui_visual` dispatches to the highest available `thought_level` (`xhigh` for `gemini-4-neon`, `high` for `gemini-4-carbon`).

---

## 2026-12-28 · Reliability audit

### Adopted
- Use the local route resolver for explicit exclusions, retries, Codex-only work and independent review selection. The coordinating agent still owns dispatch.
- Check Codex patches, enforce one timeout budget and report skipped verification separately.
- Preserve personal settings on installation and removal. Share the doctor report with status and radar.
- Require attempt IDs and explicit verification outcomes. Keep comparative savings unmeasured until a controlled trial.
- Distinguish cached upstream history, missing refs and failed fetches.

---

## 2026-12-28 (Feature Pack) - Secret-Leak Guard, Scorecard Telemetry, Opt-In Auto-Verify & Weekly Radar

### Adopted
- **Secret-leak & commit guard in `hooks/safety-guard.py`**: Blocks staging sensitive files (`.env`, `.env.*` except `.env.example`/`.sample`/`.template`, `*.pem`, `*.key`, SSH keys, `credentials.json`), raw API tokens in shell commands (`ghp_`, `github_pat_`, `sk-ant-`, `sk-proj-`, `AKIA`, `AIza`, `xox*`, PEM private keys), and staged secret diffs on `git commit` across Antigravity, Claude Code, and Codex.
- **Local model scorecard & failover ledger (`scripts/telemetry.py` + `estack-status` Scorecard tab)**: Appends structured local events (`failover`, `review_catch`, `unstick`, `arena_win`, `task_complete`) into gitignored `~/.agent-stack/telemetry.jsonl`, visualizes 30-day model reliability and recent events in `scripts/render-status.py`, and feeds real-world signals into `model-refresh`.
- **Opt-in per-repo fast auto-verify hook (`hooks/verify-fast.py` + `scripts/setup-verify-hook.py`)**: Wired globally as a dormant `PostToolUse` hook across Antigravity, Claude Code, and Codex (inactive unless `.agents/verify-fast.json` exists in the repo). Opt in via `repo-init` or `setup-verify-hook.py` to bounce fast typecheck/lint failures directly back to the coding worker.
- **Weekly autonomous `stack-radar` digest (`scripts/radar-digest.py` + T3 `schedule_task`)**: Pre-flight digest combining `doctor.py`, upstream `pstack` commit deltas, and 30-day telemetry signals, scheduled weekly on Mondays at 09:00 in T3 Code (never auto-applies changes without user approval).

---

## 2026-12-28 (Radar Pass 1) — T3 UI Integration, Context7 MCP, 3-OS CI & `RULES.md` Prune

### Adopted
- **Context7 stateless remote MCP (`https://mcp.context7.com/mcp`) in T3 Code**: Live library/framework documentation shared across Antigravity, Claude Code, and Codex aligned with the `2026-07-28` stateless MCP spec.
- **Native T3 Code UI integration**: Published `estack` theme + multi-agent sidebar row layout, pinned `estack` T3 project with 1-click toolbar buttons (`Stack Doctor`, `Sync Models`, `Update pstack`), `conventional_commits` default, and interactive animated `estack-status` dashboard (`scripts/render-status.py`).
- **Flat-delegation guardrail in `t3-pstack-adapter.md`**: Tracks Antigravity's Dec 2026 local subagent nesting limit (depth 5) by keeping delegation flat (`orchestrator` to specialist worker).
- **3-OS GitHub Actions CI (`ubuntu-latest`, `macos-latest`, `windows-latest`) + `uninstall.sh` / `uninstall.ps1` + `scripts/doctor.py`**: Verifies install, idempotency, safety hooks, policy guards, dashboard generation, and clean uninstall on real Linux, macOS, and Windows runners.

### Pruned
- **Trimmed `RULES.md` from 50 lines to 28 lines**: Removed duplicate role descriptions and failover prose already maintained in auto-generated `ACTIVE-ROLES.md` and `t3-pstack-adapter.md`, reducing always-on per-turn token overhead and removing remaining em dashes.

### Passed
- **Claude Code MCP Skills (v2.1.353)**: Plain `SKILL.md` directories already work natively across all 3 tools with zero server overhead.
- **64-way Claude subagent fan-out**: T3 Code batch ceiling + `systems_wingman` worktrees are already safer for quota.
- **Upstream `pstack` mirror commit `d15665c`**: Timestamp-only sync commit, no skill or playbook changes.

---

## 2026-12-28 — v2.0: Always-On Control Plane + Self-Evolving Radar

### Adopted
- **Control-Plane (`orchestrator`) vs. Worker-Plane (`backend_systems`, `systems_wingman`, `ui_visual`, `review_audit`) split**:
  - *Why*: Running a rate-limited flagship coder (`claude-opus-5-6` or `gpt-6.3-astra`) as the main thread caused live projects to stall when that provider hit its usage cap, and burned quota replaying 40-turn history.
  - Use Gemini Neon as the default planner and delegate scoped work when permitted.
- **Disk checkpoint (`.agents/handoff.md`)**:
  - Recover the last saved phase and inspect the working tree after an interruption.
- **Dynamic single-source model registry (`models.json` + `scripts/sync-models.py` + `model-refresh`)**:
  - *Why*: New frontier models can win any role without editing 5 files, while enforcing cross-vendor review diversity and Pareto effort defaults automatically.
- **Ecosystem radar (`stack-radar`) + Prune-on-Upgrade rule (`/no-prose` + `/eval`)**:
  - *Why*: Keeps `estack` current with upstream `pstack`, harness releases, and verified agentic patterns while deleting rules that smarter models outgrow.
- **Pareto effort defaults (`medium`/`high`, escalate only on failure) + GPT-6.3 Astra `<220K` context guardrail**:
  - Start at medium or high effort and measure full-workflow cost before claiming savings.
- **3-harness deterministic `PreToolUse` safety hook (`hooks/safety-guard.py`)**:
  - *Why*: Zero-token protection against catastrophic shell commands across Antigravity, Claude Code, and Codex.

### Passed / Deferred
- **Custom standalone orchestrator daemon**: Unnecessary—T3 Code natively provides cross-provider `delegate_task`, worktrees, shared browser (`preview_*`), PR tools, and `schedule_task`.
- **Rewriting `pstack` playbooks by hand**: Rejected in favor of pulling MIT-licensed `backnotprop/pstack` verbatim (`update-pstack.sh`) so Lauren Tan's exact stop conditions stay intact and updatable.
- **Defaulting any role to `max` / `ultra` effort**: Rejected—3×–5× cost blowup for 1–3 index points; cross-vendor unstick debugging (`Attack the Premise`) beats cranking effort on a stuck model.
