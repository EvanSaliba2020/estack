# T3 Code Adapter for `pstack`

When running `pstack` (`poteto-mode`, `interrogate`, `arena`, `swarm`, `architect`, etc.) inside **T3 Code**, apply these mappings on top of `upstream-pstack/docs/harness/claude-code.md` and `upstream-pstack/docs/harness/antigravity.md`.

## 1. Provider restrictions and selection

User restrictions apply to every role, including workers, review, retries and any tools that launch another model. A request to work solo means no delegation. No task changes the saved provider defaults unless the user asks.

Read `~/.agent-stack/ACTIVE-ROLES.md` and use the thread's `orchestrator_capabilities` result. Intersect permitted providers with enabled providers. Treat quota failures as exclusions even when T3 still lists the provider. A short catalog can omit models. Include only confirmed models in the available list.

Call `python3 ~/.agent-stack/scripts/route.py ROLE --providers IDS --models PAIRS` with comma-separated provider IDs and exact `provider/model` pairs. Add `--exclude` with prohibited providers, models or vendors. Pass `--hard` for hard tasks. Consult `models.json` for context limits and use short file pointers. Use only the resulting `targets` when delegating. T3 executes the work.

```sh
python3 ~/.agent-stack/scripts/route.py ui_visual --providers codex --models codex/gpt-6.3-astra
```

The resolver returns `ready`, `reduced` or `unavailable`. An unavailable route returns exit 1. If the user has restricted work to one provider, work locally when appropriate. Do not replace an unavailable review with a claim of independent review.

## 2. Subagents & Cross-Provider Delegation

| `pstack` Concept | T3 Code Mapping |
| :--- | :--- |
| Same-vendor subagent on current checkout (no custom settings/worktree) | Native subagent tool (`invoke_subagent` in Antigravity, `Agent` in Claude Code, `spawn_agent` in Codex). |
| **Specialist worker** (`backend_systems`, `systems_wingman`, `ui_visual`, `review_audit` — including same-model roles) | **`delegate_task`** with `mode: "async"` and explicit `target` (`providerInstanceId`, `model`, `options`) from `ACTIVE-ROLES.md` (add `isolation: "worktree"` when running parallel writers). |
| `environment: "cloud"` or parallel candidate needing an isolated checkout (`arena`, `interrogate`, `swarm`, parallel `feature`/`refactoring`) | **`delegate_task`** with `isolation: "worktree"`. Never create worktrees manually in the shell. |
| `poteto-agent` kickoff | Keep `pstack`'s required first lines in the brief: `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/worker.md before anything else.` and (for `poteto-agent` roles) `Read ~/.agent-stack/upstream-pstack/skills/poteto-mode/SKILL.md in full, including its Principles section, before any work.` |
| Flat delegation depth | Keep delegation flat (`orchestrator` to specialist worker, no nested worker-to-worker chains). Antigravity local CLI/desktop caps subagent nesting at depth 5, and delegated T3 children should do their assigned work directly. |
| Follow-up with a reviewer or continuing a delegate's thread | Fresh `delegate_task` by default (matching `pstack` and T3 Code); use `t3_thread_send` only when the user wants ongoing dialogue with the same reviewer. |
| `pstack-models.md` lookup | `~/.claude/rules/pstack-models.md` (Claude Code) or `~/.agents/pstack-models.md` (Antigravity / Codex) — both symlink to `~/.agent-stack/pstack-models.md`. |

## 3. Dispatch, retries and evidence

Stay in the active thread as the **control plane** (plan, route, integrate, verify). Do not treat a Phase 1 scaffold or multi-file build as a quick local bootstrap in the main thread: after `orchestrator_capabilities`, run `scripts/route.py` for each needed role and fan out scoped workers in parallel before writing implementation files locally.

**No same-model shortcut:** Even when a role (such as `ui_visual` or `review_audit`) resolves to the same model as the main thread (e.g., `claudeAgent/claude-opus-5-6` in a Claude thread), still delegate it to a fresh, scoped worker via `delegate_task` rather than writing those files in the control-plane thread. Delegation provides clean context, scoped file ownership, and parallel fan-out alongside `backend_systems` / `systems_wingman`—not just model switching. Write code directly in the main thread only for tiny 1–2 file fixes, small review/integration glue, explicit solo requests, or when no delegated provider is permitted. A Gemini main thread is stricter, to save finite quota: it writes no code, not even tiny fixes, uses `delegate_task` to a non-Gemini target instead of `invoke_subagent`, and overrides this only on an explicit solo request or when no other provider is permitted.

Use `backend_systems` for core systems, `systems_wingman` for targeted changes, `ui_visual` for interface/visual work and `review_audit` for code change review. For `arena`, filter candidates and judges with the same restrictions. Never expand the allowed set for a panel.

For a review, pass `--author provider/model` using the actual author after failover. Add `--high-risk` for auth, billing, destructive migrations, concurrency or netcode. This requests two different reviewer vendors, both different from the author. Report a missing seat. If permitted, request a fresh same-vendor second pass with `--allow-same-vendor` and identify it explicitly.

When a worker fails, inspect the partial diff and tests, write a handoff and re-run selection with `--attempted` listing prior provider/model pairs, `--exclude` retaining all user and quota exclusions, and `--partial-work` pointing to the handoff. Announce the replacement before dispatch. Include the original brief, checkpoint and remaining work. Stop on exhaustion. After two failed fixes, recheck the premise with an allowed different vendor where possible.

### Log each attempt

Use the actual task ID and a unique attempt ID per retry. Record one `task_complete` per attempt, including cancellations and failed attempts, through `python3 ~/.agent-stack/scripts/telemetry.py record`. Supply `--model provider/model --role ROLE --task-id TASK --attempt-id ATTEMPT --outcome pass|fail|cancelled --verification pass|fail|skipped`. Only a successful verification supports a pass. A logging failure never stops the task.

Use the same IDs for related events. For `failover` or `unstick` include `--from-model` and `--to-model`. Add a reason for a failover. For `review_catch` use `--author` and `--reviewer` for a reproduced defect. For `arena_win` include `--model`. Never log credentials, prompts or patches. These are explicit CLI calls. T3 does not supply this ledger automatically.

### Checkpoint

After each phase and before pausing, save goal, completed phases and commits, branches, exact next step and open blockers in `.agents/handoff.md`. Confirm it is ignored. On resume, check the handoff against Git status and diff, then follow pstack's session pickup playbook. Work since the last checkpoint may require reconstruction.

## 4. T3 Native Tool Mappings (Replacing Cursor-Only Steps)

| `pstack` / Cursor Tool | T3 Code Tool |
| :--- | :--- |
| `control-ui` (UI live verification, `visual-parity`) | T3 Code shared browser: `preview_status` → `preview_open` → snapshot locators (only when browser/UI verification is requested or required by the playbook; close tabs you opened before replying). |
| Metrics, profiling, `hillclimb` / `benchmark-checklist` / `model-refresh` charts | `html_preview` → `html_render` for interactive charts right in the T3 thread. |
| Placeholder visual assets or mockups | Antigravity's `image-generator` subagent (when available). |
| PR creation, linking, babysitting (`babysit`, `shipping`, `opening-a-pr`) | Use T3 Code's `pull_request_*` / `link_pull_request` / `watch_pull_request` / `ci_logs` / `ci_rerun` tools when available (fall back to `gh` if absent). Never sleep/poll CI in a shell loop. |
| Recurring checks / `/loop` (monthly `model-refresh` + `stack-radar`) | `schedule_task` (T3 Code) or `schedule` (Antigravity). |
| Cursor Automations / Bugbot | Skip with a one-line note per `pstack`'s harness rules (triage existing GitHub PR comments normally). |
