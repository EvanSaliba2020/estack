---
name: new-project
description: >-
  Scaffold a brand-new full-stack, game-dev, or hybrid repository from scratch
  into a verified walking skeleton with clean architecture, strict tooling,
  AGENTS.md, and an initial `ui_visual` UI pass. Use when starting a new project
  in an empty or newly created folder.
---

# New Project Greenfield Scaffold (`new-project`)

Take an empty or freshly created directory from a short idea to a clean, tested, git-initialized **walking skeleton** ready for `/poteto-mode`.

## Stage 1: Lock Stack & Day-0 Slice (`orchestrator`)

1. Check the directory (`ls -la`). If non-empty with an existing codebase, switch to `repo-init` instead.
2. Read `~/.agent-stack/ACTIVE-ROLES.md` and call `orchestrator_capabilities` once to confirm permitted providers and candidate models.
3. Ask concise questions **only** for missing decisions that materially change the scaffold (skip anything already specified):
   - **Kind**: Full-stack web app, web game, native/engine game, or hybrid.
   - **Preferred stack / engine / DB**: Propose crisp, fast-to-verify defaults if the user has no strong preference.
   - **Deployment target**: Determine whether the app should deploy on **Vercel**—default web apps, SPAs, and web games to **Vercel** unless the user specifies another host or the runtime requires stateful/non-serverless hosting (native/desktop binaries, persistent background workers, or dedicated game servers).
   - **Day-0 walking skeleton**: The smallest runnable vertical slice (e.g., 1 DB-backed API route + UI view, or 1 playable entity moving in a fixed-timestep loop with HUD).

## Stage 2: Scaffold Clean Architecture (Delegate to `backend_systems` / Parallel Tracks)

**Do not treat Phase 1 as a quick local bootstrap in the orchestrator thread.** Immediately after Stage 1, run `python3 ~/.agent-stack/scripts/route.py backend_systems --providers <ids>` (plus `systems_wingman` / `ui_visual` when independent tracks can run concurrently in worktrees) and fan out via `delegate_task`. Write the scaffold locally only if the user explicitly requested solo work or no delegated provider is permitted:

- **Tooling from commit #1**:
  - `.gitignore` (include `.agents/handoff.md` so local orchestration checkpoints never dirty commits), strict typecheck config (e.g. TypeScript `strict: true`, `cargo clippy`), linter/formatter, and runnable `dev`, `build`, `typecheck`, `lint`, and `test` scripts.
- **Full-stack layout**:
  - Clear boundaries for shared types/contracts, backend/API/DB, frontend/UI, and tests.
  - One working end-to-end health/walking-skeleton slice with a real test.
- **Vercel deployment readiness** *(when Vercel is selected)*:
  - Keep production builds zero-config or add a minimal `vercel.json` (e.g., SPA fallback rewrites, headers, or route config when needed).
  - Automatically install `@vercel/analytics` and wire **Vercel Web Analytics** at the app root (`<Analytics />` from `@vercel/analytics/next` for Next.js, `@vercel/analytics/react` for React/Vite, or `inject()` from `@vercel/analytics` for non-React frontends).
  - Document required environment variables in `.env.example`, avoid hardcoded `localhost` URLs, and note Vercel build/output settings (plus enabling Web Analytics in the Vercel dashboard) in `AGENTS.md`.
- **Game-dev layout** *(when applicable)*:
  - Strict Day-1 separation between **`sim/`** (pure, deterministic, fixed-timestep simulation/state with zero render/DOM coupling + headless unit tests) and **`render/` + `ui/`** (canvas/engine rendering, input mapping, HUD).
  - Seeded RNG / deterministic tick helper (`step(state, input, dt)`) so agents can always verify mechanics headlessly.
- **Canonical `AGENTS.md`** (under ~120 lines; do **not** create `CLAUDE.md`):
  - Overview, directory map, exact commands, architecture boundaries, verification/playtest path, and core invariants.

## Stage 3: Initial Visual / Playable Pass (Delegate to `ui_visual`)

When the project has a web UI or game visual layer:
- Run `python3 ~/.agent-stack/scripts/route.py ui_visual --providers <ids>` and delegate to a fresh, scoped **`ui_visual`** worker via `delegate_task` (`defaultEffort`, `role: "implementation"`) following `ui-ux`—**even when `ui_visual` resolves to the same model as the orchestrator thread** (do not absorb UI/visual implementation into the main thread):
  - **Full-stack**: Set up clean base design tokens, responsive layout shell, and loading/empty/error primitives.
  - **Game dev**: Wire clean initial HUD/start overlay and, if helpful, generate 1–2 crisp placeholder sprites/icons via `image-generator`.
  - If web-based and browser checks are appropriate, verify the running app renders cleanly with zero console errors via T3's `preview_*` tools.

## Stage 4: Prove It Works, Wire T3 Project & Land Commit #1 (`orchestrator`)

1. Run the full verification suite documented in `AGENTS.md` (`typecheck`, `lint`, `test`, `build`) and record observed results.
2. **T3 Code project wiring (when running inside T3 Code):** Check `t3_project_list` for the current repo. If registered (or after creating it), call `t3_project_update` to set:
   - `defaultModelSelection` to the active `orchestrator` primary model from `~/.agent-stack/models.json` (e.g., `antigravity` / `gemini-4-neon` with `thought_level: "medium"`).
   - 1-click toolbar `scripts` for `dev` (`play`), `test` (`test`), `lint` (`lint`), `build` (`build`), plus a dependency-install setup script with `runOnWorktreeCreate: true` so delegated worktrees boot ready to test.
3. Run `python3 ~/.agent-stack/scripts/setup-verify-hook.py .` to auto-configure `.agents/verify-fast.json` when fast checks are detected (so `hooks/verify-fast.py` automatically validates edits across all 3 harnesses from commit #1).
4. Create a clean initial commit (e.g., `chore: scaffold <project> walking skeleton`) and write the initial `.agents/handoff.md` checkpoint.
5. Offer once: running `pstack`'s `create-verification-skill` to lock in an end-to-end app verification skill.
6. Hand back a concise summary so subsequent features flow straight into `/poteto-mode`.
