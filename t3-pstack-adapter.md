# T3 Code Adapter for `pstack`

When running `pstack` (`poteto-mode`, `interrogate`, `arena`, `swarm`, `architect`, etc.) inside **T3 Code**, apply these mappings on top of `upstream-pstack/docs/harness/claude-code.md` and `upstream-pstack/docs/harness/antigravity.md`.

T3 Code unlocks **true cross-provider delegation** (`claudeAgent` + `antigravity` + optional `codex`), so never downgrade a cross-vendor `pstack` seat to `inherit-parent` when that provider is available in `orchestrator_capabilities`.

## 1. Model Translation (`pstack-models.md` → T3 Code)

`pstack-models.md` uses portable `<family> <effort>` values (e.g., `opus medium`, `opus high`, `gemini-4-neon high`) so the same file works in **both** standalone Claude Code and T3 Code. Call `orchestrator_capabilities` once per thread before delegating, then map:

| Value in `pstack-models.md` | Native Subagent (Same Provider) | T3 `delegate_task` Target |
| :--- | :--- | :--- |
| `opus <effort>` | Claude `Agent`: `model: "opus"`, `effort: "<effort>"` | `providerInstanceId: "claudeAgent"`, latest Opus (e.g. `claude-opus-5-6`), `options: { effort: "<effort>" }` |
| `sonnet <effort>` | Claude `Agent`: `model: "sonnet"`, `effort: "<effort>"` | `providerInstanceId: "claudeAgent"`, latest Sonnet (e.g. `claude-sonnet-5-6`), `options: { effort: "<effort>" }` |
| `gemini-4-neon <level>` | Antigravity `invoke_subagent`: `Model: "inherit"` (if parent is Neon) | `providerInstanceId: "antigravity"`, `model: "gemini-4-neon"`, `options: { thought_level: "<level>" }` |
| `codex` (optional) | Codex `spawn_agent` | `providerInstanceId: "codex"` (prefer GPT-6.3 Astra, `medium` small tasks / `high` lead & debug; only when `canRunChildTask: true`; keep input `<220K` tokens) |

## 2. Subagents & Cross-Provider Delegation

| `pstack` Concept | T3 Code Mapping |
| :--- | :--- |
| Same-vendor subagent on current checkout (no custom settings/worktree) | Native subagent tool (`Agent` in Claude Code, `invoke_subagent` in Antigravity, `spawn_agent` in Codex). |
| **Cross-vendor subagent** (e.g., Opus spawning **Gemini Neon** or **Codex**, or Neon spawning **Claude Opus**) | **`delegate_task`** with `mode: "async"` and explicit `target` from Section 1. |
| `environment: "cloud"` or parallel candidate needing an isolated checkout (`arena`, `interrogate`, parallel `feature`/`refactoring`) | **`delegate_task`** with `isolation: "worktree"`. Never create worktrees manually in the shell. |
| `poteto-agent` kickoff | Keep `pstack`'s required first lines in the brief: `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/worker.md before anything else.` and (for `poteto-agent` roles) `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/SKILL.md in full, including its Principles section, before any work.` |
| Follow-up with a reviewer or continuing a delegate's thread | Fresh `delegate_task` by default (matching `pstack` and T3 Code); use `t3_thread_send` only when the user wants ongoing dialogue with the same reviewer. |
| `pstack-models.md` lookup | `~/.claude/rules/pstack-models.md` (Claude Code) or `~/.agents/pstack-models.md` (Antigravity / Codex) — both symlink to `~/.agent-stack/pstack-models.md`. |

## 3. Role Routing, Effort Tiers & Automatic Fallback Protocol

When `poteto-mode` runs a playbook in T3 Code, start at the token-saving sweet spot and escalate **one tier** only if a check fails, the agent loops twice, or the task is critical security/architecture (never default to `max`):

- **Standard features, refactoring, prose/judgment, swarm workers** → Active Lead at **`medium`** (ideal: **Claude Opus 5.6** `effort: "medium"`).
- **Hard bugs (`bug-fix`), `perf-issue`, `hillclimb`, complex architecture / core game simulation** → Active Lead at **`high`** (ideal: **Claude Opus 5.6** `effort: "high"`; escalate to `xhigh` only if stuck).
- **Smaller, well-scoped dev tasks & parallel systems worktrees** → When `codex` is authenticated (`canRunChildTask: true`), proactively hand off smaller, clearly specified tasks (CRUD/endpoints, isolated bug fixes, utilities, boilerplate, mechanical refactors, parallel backend/game-systems worktrees) to **Codex (GPT-6.3 Astra)** at **`medium`** (`high` for hard debug; keep context `<220K` tokens to avoid the 272K 2× pricing cliff). Otherwise handle on the active Lead.
- **UI/UX implementation, prototypes, quick edits (`neon-ui-ux`)** → **Gemini Neon** (`antigravity` / `gemini-4-neon`, `thought_level: "medium"`). For pixel-exact **`visual-parity`**, use **`high`**. If Gemini Neon is already leading, execute directly or via `invoke_subagent`.
- **Testing & QA steps** (`tdd`, verification suites, E2E/browser tests, headless sim tests) → **Gemini Neon** (`role: "test"`, `thought_level: "high"`), or run directly when Neon is leading.
- **Adversarial review (`interrogate`), `arena` cross-judge & `neon-audit`** → Always choose a **different model family** from the author whenever possible:
  - Author = Claude → **Gemini Neon** (`thought_level: "high"`; escalate to `xhigh` only for critical security/architecture audits) (+ `codex` at `high` on high-risk diffs when signed in).
  - Author = Gemini Neon → **Codex** (`high`, if signed in) → `antigravity` / `claude-opus-5-5` (`medium`) or `claude-sonnet-5-5` (`medium`) → `claudeAgent` / `claude-sonnet-5-6` (`medium`) → fresh `antigravity` / `gemini-4-carbon` (`high`) or fresh isolated `gemini-4-neon` (`high`, explicitly noting cross-vendor review was unavailable).

### Handling Quota / Rate-Limit / Provider Failures

1. **Before delegating**: Filter every ladder through `orchestrator_capabilities` (skip any provider where `canRunChildTask` is `false`).
2. **On `delegate_task` quota, rate-limit, or auth failure**:
   - Announce the fallback in one line (`Fallback: <provider/model> hit usage/availability limit; switching to <next provider/model>.`).
   - Step once to the next available tier in the user-authorized ladder from `~/.agent-stack/RULES.md` Section 4:
     - **Lead / Backend / Systems**: `claudeAgent/claude-opus-5-6` (`medium`/`high`) → `codex` (GPT-6.3 Astra `medium`/`high`; auto-skipped until signed in) → `antigravity/claude-opus-5-5` (`medium`/`high`) → `antigravity/gemini-4-neon` (`high`).
     - **UI/UX / Testing / Audits**: `antigravity/gemini-4-neon` (`medium`/`high`) → `antigravity/gemini-4-carbon` (`medium`/`high`) → `claudeAgent/claude-sonnet-5-6` (`medium`/`high`).
   - Spawn a **fresh** child with the original brief and any partial progress (or execute directly in the lead thread if the fallback is the current thread's model).
   - Never loop endlessly: try each tier at most once. If every tier fails, pause cleanly (`pause-safely`) and report exact state to the user.
3. **Mid-task main-thread cap (user switches threads/models)**:
   - When the user opens a fallback thread (e.g., **Antigravity Claude Opus 5.5**, **Codex**, or **Gemini Neon**) because Claude Code hit its usage cap:
     - Read `git status`, `git diff`, recent commits, and `t3_thread_read` (if the user referenced the previous thread).
     - Follow `pstack`'s `playbooks/session-pickup.md` and take over as active Lead, automatically rotating the reviewer seat to a different model family per the table above.

## 4. T3 Native Tool Mappings (Replacing Cursor-Only Steps)

| `pstack` / Cursor Tool | T3 Code Tool |
| :--- | :--- |
| `control-ui` (UI/web-game live verification, `visual-parity`) | T3 Code shared browser: `preview_status` → `preview_open` → snapshot locators (only when browser/UI verification is requested or required by the playbook; close tabs you opened before replying). |
| Metrics, profiling, `hillclimb` / `benchmark-checklist` charts | `html_preview` → `html_render` for interactive charts right in the T3 thread. |
| Placeholder game sprites, textures, or UI mockups | Antigravity's `image-generator` subagent (invoked via Gemini Neon). |
| PR creation, linking, babysitting (`babysit`, `shipping`, `opening-a-pr`) | Use T3 Code's `pull_request_*` / `link_pull_request` / `watch_pull_request` / `ci_logs` / `ci_rerun` tools when available (fall back to `gh` if absent). Never sleep/poll CI in a shell loop. |
| Recurring checks / `/loop` | `schedule_task` (T3 Code) or `schedule` (Antigravity). |
| Cursor Automations / Bugbot | Skip with a one-line note per `pstack`'s harness rules (triage existing GitHub PR comments normally). |
