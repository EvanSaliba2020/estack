# T3 Code Adapter for `pstack`

When running `pstack` (`poteto-mode`, `interrogate`, `arena`, `swarm`, `architect`, etc.) inside **T3 Code**, apply these mappings on top of `upstream-pstack/docs/harness/claude-code.md` and `upstream-pstack/docs/harness/antigravity.md`.

T3 Code unlocks **true cross-provider delegation** (`claudeAgent` + `codex` + `antigravity`), so never downgrade a cross-vendor `pstack` seat to `inherit-parent` when that provider is available in `orchestrator_capabilities`.

## 1. Model Translation (`pstack-models.md` → T3 Code)

`pstack-models.md` uses portable `<model> <effort>` values so the same file works in standalone CLIs and T3 Code. Call `orchestrator_capabilities` once per thread before delegating, then map:

| Value in `pstack-models.md` | Native Subagent (Same Provider) | T3 `delegate_task` Target |
| :--- | :--- | :--- |
| `opus <effort>` | Claude `Agent`: `model: "opus"`, `effort: "<effort>"` | `providerInstanceId: "claudeAgent"`, `model: "claude-opus-5-6"`, `options: { effort: "<effort>" }` |
| `sonnet <effort>` | Claude `Agent`: `model: "sonnet"`, `effort: "<effort>"` | `providerInstanceId: "claudeAgent"`, `model: "claude-sonnet-5-6"`, `options: { effort: "<effort>" }` |
| `gpt-6.3-astra <level>` | Codex `spawn_agent` | `providerInstanceId: "codex"`, `model: "gpt-6.3-astra"`, `options: { reasoningEffort: "<level>" }` *(keep brief `<220K` tokens)* |
| `gemini-4-neon <level>` | Antigravity `invoke_subagent`: `Model: "inherit"` (if parent is Neon) | `providerInstanceId: "antigravity"`, `model: "gemini-4-neon"`, `options: { thought_level: "<level>" }` |

## 2. Subagents & Cross-Provider Delegation

| `pstack` Concept | T3 Code Mapping |
| :--- | :--- |
| Same-vendor subagent on current checkout (no custom settings/worktree) | Native subagent tool (`Agent` in Claude Code, `invoke_subagent` in Antigravity, `spawn_agent` in Codex). |
| **Cross-vendor subagent** (e.g., Opus spawning **Codex** or **Gemini Neon**) | **`delegate_task`** with `mode: "async"` and explicit `target` from Section 1. |
| `environment: "cloud"` or parallel candidate needing an isolated checkout (`arena`, `interrogate`, `swarm`, parallel `feature`/`refactoring`) | **`delegate_task`** with `isolation: "worktree"`. Never create worktrees manually in the shell. |
| `poteto-agent` kickoff | Keep `pstack`'s required first lines in the brief: `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/worker.md before anything else.` and (for `poteto-agent` roles) `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/SKILL.md in full, including its Principles section, before any work.` |
| Codex brief hygiene (`<220K` cliff) | Pass exact `file:line` pointers, symbol names, and narrow scopes—never paste huge files—so `gpt-6.3-astra` stays comfortably below its 272K 2× pricing tier. |
| Follow-up with a reviewer or continuing a delegate's thread | Fresh `delegate_task` by default (matching `pstack` and T3 Code); use `t3_thread_send` only when the user wants ongoing dialogue with the same reviewer. |
| `pstack-models.md` lookup | `~/.claude/rules/pstack-models.md` (Claude Code) or `~/.agents/pstack-models.md` (Antigravity / Codex) — both symlink to `~/.agent-stack/pstack-models.md`. |

## 3. Role Routing, Effort Tiers, Unstick & Fallback Protocol

When `poteto-mode` runs a playbook in T3 Code, start at the token-saving sweet spot and escalate **one tier** only if a check fails or the task is critical security/architecture (never default to `max`):

- **Standard features, refactoring, prose/judgment** → Active Lead at **`medium`** (ideal: `claudeAgent/claude-opus-5-6`, `effort: "medium"`).
- **Hard bugs (`bug-fix`), `perf-issue`, `hillclimb`, complex architecture / core game simulation** → Active Lead at **`high`** (ideal: `claudeAgent/claude-opus-5-6`, `effort: "high"`).
- **Cross-vendor "Unstick" Rule**: If the Lead fails the same bug or verification check **twice**, delegate a fresh root-cause hunt to a different model family (**`codex/gpt-6.3-astra`** with `reasoningEffort: "high"`, or **`antigravity/gemini-4-neon`** with `thought_level: "high"` if Codex is leading) *before* escalating to `xhigh`/`max`.
- **Smaller, well-scoped dev tasks & `swarm` mechanical sweeps** → When `codex` is authenticated (`canRunChildTask: true`), proactively delegate focused tasks (CRUD/endpoints, isolated bug fixes, utilities, boilerplate, mechanical refactors, parallel `swarm` worktrees) to **`codex/gpt-6.3-astra`** with `options: { reasoningEffort: "medium" }` (`"high"` for hard debug; pointer-only briefs `<220K` tokens).
- **UI/UX implementation, prototypes, quick edits (`neon-ui-ux`)** → **`antigravity/gemini-4-neon`** with `options: { thought_level: "medium" }`. For pixel-exact **`visual-parity`**, use **`"high"`**.
- **Testing & QA steps** (`tdd`, verification suites, E2E/browser tests, headless sim tests) → **`antigravity/gemini-4-neon`** (`role: "test"`, `thought_level: "high"`).
- **3-Vendor `arena` & Adversarial Review (`interrogate` / `neon-audit`)**:
  - `arena runners`: `claude-opus-5-6` (`medium`) + `gpt-6.3-astra` (`medium`) + `gemini-4-neon` (`high`), each in its own `isolation: "worktree"`.
  - `arena` cross-judge & `interrogate` always pick a **different model family** from the author:
    - Author = **Claude** → `antigravity/gemini-4-neon` (`high`) (+ `codex/gpt-6.3-astra` `high` on high-risk diffs: auth, billing, destructive migrations, concurrency, netcode).
    - Author = **Codex** → `antigravity/gemini-4-neon` (`high`) (+ `claudeAgent/claude-opus-5-6` `medium` on high-risk diffs if available).
    - Author = **Gemini Neon** → `codex/gpt-6.3-astra` (`high`) → `antigravity/claude-opus-5-5` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → fresh `antigravity/gemini-4-carbon` (`high`).

### Handling Quota / Rate-Limit / Provider Failures

1. **Before delegating**: Filter every ladder through `orchestrator_capabilities` (skip any provider where `canRunChildTask` is `false`).
2. **On `delegate_task` quota, rate-limit, or auth failure**:
   - Announce the fallback in one line (`Fallback: <provider/model> hit usage/availability limit; switching to <next provider/model>.`).
   - Step once to the next available tier in the user-authorized ladder from `~/.agent-stack/RULES.md` Section 4:
     - **Lead / Backend / Systems**: `claudeAgent/claude-opus-5-6` (`medium`/`high`) → `codex/gpt-6.3-astra` (`medium`/`high`) → `antigravity/claude-opus-5-5` (`medium`/`high`) → `antigravity/gemini-4-neon` (`high`).
     - **UI/UX / Testing / Audits**: `antigravity/gemini-4-neon` (`medium`/`high`) → `antigravity/gemini-4-carbon` (`medium`/`high`) → `claudeAgent/claude-sonnet-5-6` (`medium`/`high`).
   - Spawn a **fresh** child with the original brief and any partial progress (or execute directly in the lead thread if the fallback is the current thread's model).
   - Never loop endlessly: try each tier at most once. If every tier fails, pause cleanly (`pause-safely`) and report exact state to the user.
3. **Mid-task main-thread cap (user switches threads/models)**:
   - Read `git status`, `git diff`, recent commits, and `t3_thread_read` (if the user referenced the previous thread), follow `pstack`'s `playbooks/session-pickup.md`, and rotate the reviewer seat to a different model family.

## 4. T3 Native Tool Mappings (Replacing Cursor-Only Steps)

| `pstack` / Cursor Tool | T3 Code Tool |
| :--- | :--- |
| `control-ui` (UI/web-game live verification, `visual-parity`) | T3 Code shared browser: `preview_status` → `preview_open` → snapshot locators (only when browser/UI verification is requested or required by the playbook; close tabs you opened before replying). |
| Metrics, profiling, `hillclimb` / `benchmark-checklist` charts | `html_preview` → `html_render` for interactive charts right in the T3 thread. |
| Placeholder game sprites, textures, or UI mockups | Antigravity's `image-generator` subagent (invoked via Gemini Neon). |
| PR creation, linking, babysitting (`babysit`, `shipping`, `opening-a-pr`) | Use T3 Code's `pull_request_*` / `link_pull_request` / `watch_pull_request` / `ci_logs` / `ci_rerun` tools when available (fall back to `gh` if absent). Never sleep/poll CI in a shell loop. |
| Recurring checks / `/loop` | `schedule_task` (T3 Code) or `schedule` (Antigravity). |
| Cursor Automations / Bugbot | Skip with a one-line note per `pstack`'s harness rules (triage existing GitHub PR comments normally). |
