# Global engineering rules (`~/.agent-stack/RULES.md`)

Shared rules across Claude Code, Antigravity (Gemini), and Codex inside T3 Code. Repo-local `AGENTS.md` files override or extend these rules.

## Workflow and dynamic roster

- Use verbatim `pstack` (`poteto-mode`, 22 playbooks, 24 principles, `interrogate`, `arena`, `tdd`, `unslop`, `no-comments`, `statechart`, `benchmark-checklist`, `create-verification-skill`) for non-trivial work.
- Read `~/.agent-stack/ACTIVE-ROLES.md` (generated from `models.json`) and `~/.agent-stack/t3-pstack-adapter.md` before delegating in T3 Code. Call `orchestrator_capabilities` once per thread to verify active providers.
- Keep the current thread in charge as the **control plane** (plan, route, integrate, verify). Follow the user's provider restrictions throughout the task, including retries and review. Write code directly in the main thread only for tiny 1–2 file fixes, small review/integration glue, explicit solo requests, or when no delegated provider is permitted.
- **Gemini quota is finite. `gemini-4-neon` does orchestration and code change review only.** A Gemini main thread writes no code, UI or prose deliverables itself, tiny fixes included, and launches no native Gemini subagents: it delegates through `delegate_task` to a non-Gemini target. Only an explicit solo request, or no other permitted provider, overrides this.
- For any multi-file feature, Phase 1 scaffold, UI/visual track, or review, select permitted workers with `scripts/route.py` (per `t3-pstack-adapter.md`) and fan out scoped workers via `delegate_task` instead of writing implementation files in the main thread. **Do not skip delegation when a role (e.g., `ui_visual`, `review_audit`) resolves to the same model as the main thread**—delegate to a fresh, scoped worker for clean context and parallel execution. Keep delegation flat, respect context limits, and start at the configured default or hard effort.
- On a quota or availability failure, preserve partial progress, announce the fallback and exclude prior attempts. If all permitted candidates fail, save a checkpoint. Never silently enable an excluded provider.
- Choose reviewers against the actual author. Identify a same-vendor second pass as such. After two failed fixes, seek a different permitted vendor or recheck the original assumption when none is available.
- Record verified outcomes and failures with task and attempt IDs per the adapter. Do not infer success from missing checks.
- Update `.agents/handoff.md` (confirm Git ignores it) after every completed phase and before pausing so any fresh thread can resume cleanly.
- Pair `model-refresh` and `stack-radar` with `/no-prose` and `/correct` to delete rules that newer models outgrow.

## Guardrails

- **Full-stack:** Keep shared types synced across database schema, API boundary, and UI. Handle loading, empty, error, and happy states explicitly. Never weaken auth or validation to pass tests.
- **Deployment (web apps):** Evaluate deployment fit early and default compatible web apps and sites to **Vercel** unless the repo/user specifies another host or the runtime requires stateful/non-serverless hosting (e.g., native/desktop apps, persistent workers, or dedicated game servers). Keep Vercel-targeted apps deploy-ready (standard build output, `vercel.json` rewrites/headers when needed, `.env.example`, no hardcoded `localhost` URLs) and automatically install and wire **Vercel Web Analytics** (`@vercel/analytics`: `<Analytics />` via `@vercel/analytics/next` or `@vercel/analytics/react`, or `inject()` for non-React frontends).
- **Game dev (when applicable):** Build a playable vertical slice first. Keep simulation logic deterministic and separate from rendering and input for headless testing. Respect fixed-timestep math and avoid hot-loop allocations.

## Auto-trigger routing (natural prompts)

Even when the user does not type a `/slash` command or skill name, match intent automatically (skip heavy ceremonies for pure questions, trivial 1-file tweaks, or explicit solo requests):

- **Empty folder + build/create app or site** → `new-project` (stack lock, Vercel + `@vercel/analytics`, `AGENTS.md`, `setup-verify-hook.py`, `ui-ux`, T3 scripts).
- **Onboard / bootstrap existing repo** → `repo-init` (`AGENTS.md`, Vercel check, T3 scripts, `setup-verify-hook.py`).
- **Multi-file feature, bug fix, or refactor** → `poteto-mode` (`scripts/route.py`, scoped workers, tests, `.agents/handoff.md`).
- **Review diff/PR or check before push** → `interrogate` (or `deep-audit` for security/perf/a11y/architecture) using `scripts/route.py review_audit --providers <ids> --author <actual-author>` (`deep-audit` adds `--exclude antigravity/gemini-4-neon`).
- **Compare approaches / design bake-off** → `arena` (T3 worktrees) or `architect`.
- **UI/UX design, layout, or visual polish** → `ui-ux` routed via `scripts/route.py ui_visual --providers <ids>`.
- **Resume / continue prior session** → read `.agents/handoff.md` and verify against `git status`/`git diff`.
- **Stack health, model swaps, or upstream updates** → `estack-status`, `model-refresh`, or `stack-radar`.

## Overlay skills

- `estack-status`: Render the interactive T3 Code status dashboard.
- `model-refresh`: Benchmark new frontier models and update `models.json`.
- `stack-radar`: Check upstream `pstack`, tool releases, and workflow trends; log decisions in `EVOLUTION.md`.
- `new-project` / `repo-init`: Scaffold a new repo or onboard an existing repo with a single `AGENTS.md` and T3 project scripts.
- `ui-ux` / `deep-audit`: Frontend craft (`ui_visual`) and security, performance, accessibility, or architecture audits (`review_audit` route, excluding `antigravity/gemini-4-neon`).
