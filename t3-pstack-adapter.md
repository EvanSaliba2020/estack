# T3 Code Adapter for `pstack`

When running `pstack` (`poteto-mode`, `interrogate`, `arena`, `swarm`, `architect`, etc.) inside **T3 Code**, apply these mappings on top of `upstream-pstack/docs/harness/claude-code.md` and `upstream-pstack/docs/harness/antigravity.md`.

T3 Code unlocks **true cross-provider delegation** (`antigravity` + `claudeAgent` + `codex`), so never downgrade a cross-vendor `pstack` seat to `inherit-parent` when that provider is available in `orchestrator_capabilities`.

## 1. Dynamic Model Resolution (`models.json` → `ACTIVE-ROLES.md` → T3 Code)

Never rely on hardcoded model IDs. Always read `~/.agent-stack/ACTIVE-ROLES.md` (generated from `~/.agent-stack/models.json`) and call `orchestrator_capabilities` once per thread before delegating:
- Match each `pstack-models.md` alias (`<alias> <effort>`) to its exact `providerInstanceId`, `model`, and `optionKey` (`effort`, `reasoningEffort`, or `thought_level`) from the **T3 `delegate_task` Exact Target Map** in `ACTIVE-ROLES.md`.
- If a model lists a `contextSoftCapTokens` cap (e.g., `<220K`), pass pointer-only briefs (`file:line`, symbol names, focused scope) rather than pasting full files.

## 2. Subagents & Cross-Provider Delegation

| `pstack` Concept | T3 Code Mapping |
| :--- | :--- |
| Same-vendor subagent on current checkout (no custom settings/worktree) | Native subagent tool (`invoke_subagent` in Antigravity, `Agent` in Claude Code, `spawn_agent` in Codex). |
| **Cross-vendor specialist worker** (`backend_systems`, `systems_wingman`, `ui_visual`, `review_audit`) | **`delegate_task`** with `mode: "async"` and explicit `target` (`providerInstanceId`, `model`, `options`) from `ACTIVE-ROLES.md`. |
| `environment: "cloud"` or parallel candidate needing an isolated checkout (`arena`, `interrogate`, `swarm`, parallel `feature`/`refactoring`) | **`delegate_task`** with `isolation: "worktree"`. Never create worktrees manually in the shell. |
| `poteto-agent` kickoff | Keep `pstack`'s required first lines in the brief: `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/worker.md before anything else.` and (for `poteto-agent` roles) `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/SKILL.md in full, including its Principles section, before any work.` |
| Flat delegation depth | Keep delegation flat (`orchestrator` to specialist worker, no nested worker-to-worker chains). Antigravity local CLI/desktop caps subagent nesting at depth 5, and delegated T3 children should do their assigned work directly. |
| Follow-up with a reviewer or continuing a delegate's thread | Fresh `delegate_task` by default (matching `pstack` and T3 Code); use `t3_thread_send` only when the user wants ongoing dialogue with the same reviewer. |
| `pstack-models.md` lookup | `~/.claude/rules/pstack-models.md` (Claude Code) or `~/.agents/pstack-models.md` (Antigravity / Codex) — both symlink to `~/.agent-stack/pstack-models.md`. |

## 3. Control-Plane Routing, Checkpointing & Live Failover Protocol

The main T3 thread runs as **`orchestrator`** (see `ACTIVE-ROLES.md`) so it stays alive with high quota headroom and dispatches specialists as short-lived, fresh `delegate_task` workers:

- **Core backend, schemas, APIs, auth, complex architecture** → Delegate to `backend_systems` at `defaultEffort` (standard features/refactors) or `hardEffort` (`bug-fix`, `perf-issue`, `hillclimb`, architecture).
- **Smaller well-scoped dev tasks & `swarm` mechanical sweeps** → Delegate focused backend/CRUD/utility slices and parallel `swarm` worktrees to `systems_wingman` at `defaultEffort` (`hardEffort` for hard debug).
- **Cross-vendor "Unstick" Rule**: If a worker fails the same bug or verification gate **twice**, delegate a fresh root-cause hunt to a different vendor (`systems_wingman`, or `review_audit` if `systems_wingman` authored it) at `hardEffort` *before* escalating the same model to `xhigh`/`max`.
- **UI/UX implementation, prototypes (`ui-ux`) & `visual-parity`** → Delegate to a fresh `ui_visual` worker at `defaultEffort` (`hardEffort` for `visual-parity`).
- **Testing & QA (`tdd`, verification suites, E2E/browser tests)** → Delegate to a fresh `review_audit` worker at `hardEffort` (`role: "test"`).
- **3-Vendor `arena` & Adversarial Review (`interrogate` / `deep-audit`)**:
  - `arena` uses the 3-vendor runners from `pstack-models.md` in separate `isolation: "worktree"` checkouts, judged by the first entry in `arena cross-judge pool` from a **different vendor** than the parent/author.
  - `interrogate` always spawns a **fresh** `review_audit` worker from a **different vendor** than whoever authored the code. On high-risk diffs (auth, billing, destructive migrations, concurrency, netcode), add `highRiskSecondAdversary` from `ACTIVE-ROLES.md` in parallel.

### Live Worker Failover & Crash-Proof Checkpointing

1. **Before delegating**: Filter each role's fallback ladder in `ACTIVE-ROLES.md` through `orchestrator_capabilities` (skip any provider where `canRunChildTask` is `false`).
2. **Live failover on `delegate_task` quota, rate-limit, or auth failure**:
   - Because `orchestrator` stays alive in the main thread, catch the error without stalling the project.
   - Announce the failover in one line (`Fallback: <provider/model> hit usage/availability limit; re-delegating to <next provider/model>.`).
   - Record the event cleanly in local telemetry (fire-and-forget, never block on it):
     - Failover: `python3 ~/.agent-stack/scripts/telemetry.py record failover --role <role> --from-model <provider/model> --to-model <next> --reason quota_cap`
     - Cross-vendor review catch / unstick / `/arena` win: `python3 ~/.agent-stack/scripts/telemetry.py record <review_catch|unstick|arena_win> ...`
   - Step once to the next available tier in that role's fallback ladder and spawn a **fresh** child with the original brief and any partial progress.
   - Never loop endlessly: try each tier at most once. If every tier fails, update `.agents/handoff.md` (`pause-safely`) and report exact state.
3. **Phase checkpointing (`.agents/handoff.md`)**:
   - After every completed phase (and before pausing), write/update `.agents/handoff.md` (gitignored) with:
     - `## Goal`
     - `## Completed Phases` (with commit SHAs)
     - `## Active Branches / Worktrees`
     - `## Next Exact Step`
     - `## Open Findings / Blockers`
   - To resume from a new thread on *any* model: read `.agents/handoff.md`, `git status`, `git diff`, and `t3_thread_read` (if a prior thread ID is given), then continue via `pstack`'s `playbooks/session-pickup.md`.

## 4. T3 Native Tool Mappings (Replacing Cursor-Only Steps)

| `pstack` / Cursor Tool | T3 Code Tool |
| :--- | :--- |
| `control-ui` (UI live verification, `visual-parity`) | T3 Code shared browser: `preview_status` → `preview_open` → snapshot locators (only when browser/UI verification is requested or required by the playbook; close tabs you opened before replying). |
| Metrics, profiling, `hillclimb` / `benchmark-checklist` / `model-refresh` charts | `html_preview` → `html_render` for interactive charts right in the T3 thread. |
| Placeholder visual assets or mockups | Antigravity's `image-generator` subagent (when available). |
| PR creation, linking, babysitting (`babysit`, `shipping`, `opening-a-pr`) | Use T3 Code's `pull_request_*` / `link_pull_request` / `watch_pull_request` / `ci_logs` / `ci_rerun` tools when available (fall back to `gh` if absent). Never sleep/poll CI in a shell loop. |
| Recurring checks / `/loop` (monthly `model-refresh` + `stack-radar`) | `schedule_task` (T3 Code) or `schedule` (Antigravity). |
| Cursor Automations / Bugbot | Skip with a one-line note per `pstack`'s harness rules (triage existing GitHub PR comments normally). |
