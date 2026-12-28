---
name: new-project
description: >-
  Scaffold a brand-new full-stack, game-dev, or hybrid repository from scratch
  into a verified walking skeleton with clean architecture, strict tooling,
  AGENTS.md, and an initial Gemini Neon UI/HUD pass. Use when starting a new
  project in an empty or newly created folder.
---

# New Project Greenfield Scaffold (`new-project`)

Take an empty or freshly created directory from a short idea to a clean, tested, git-initialized **walking skeleton** ready for `/poteto-mode`.

## Stage 1: Lock Stack & Day-0 Slice (Active Lead — Claude Opus, or Fallback Lead per `RULES.md`)

1. Check the directory (`ls -la`). If non-empty with an existing codebase, switch to `repo-init` instead.
2. Call `orchestrator_capabilities` once to confirm active providers (`claudeAgent`, `antigravity`, and optional `codex`) and apply the fallback ladder in `~/.agent-stack/RULES.md` if Claude Opus is unavailable or capped.
3. Ask concise questions **only** for missing decisions that materially change the scaffold (skip anything already specified):
   - **Kind**: Full-stack web app, web game (Canvas/Three.js/Phaser/Pixi), native/engine game (Godot, Bevy, Unity), or hybrid (multiplayer game + backend).
   - **Preferred stack / engine / DB**: Propose crisp, fast-to-verify defaults if the user has no strong preference.
   - **Day-0 walking skeleton**: The smallest runnable vertical slice (e.g., 1 DB-backed API route + UI view, or 1 playable entity moving in a fixed-timestep loop with HUD).

## Stage 2: Scaffold Clean Architecture (Active Lead)

Initialize `git` and create the minimal, idiomatic project structure—avoiding bloated starter templates and speculative abstractions:

- **Tooling from commit #1**:
  - `.gitignore`, strict typecheck config (e.g. TypeScript `strict: true`, `cargo clippy`, etc.), linter/formatter, and runnable `dev`, `build`, `typecheck`, `lint`, and `test` scripts.
- **Full-stack layout**:
  - Clear boundaries for shared types/contracts, backend/API/DB, frontend/UI, and tests.
  - One working end-to-end health/walking-skeleton slice with a real test.
- **Game-dev layout**:
  - Strict Day-1 separation between **`sim/`** (pure, deterministic, fixed-timestep simulation/state with zero render/DOM coupling + headless unit tests) and **`render/` + `ui/`** (canvas/engine rendering, input mapping, HUD).
  - Seeded RNG / deterministic tick helper (`step(state, input, dt)`) so agents can always verify mechanics headlessly.
- **Canonical `AGENTS.md`** (under ~120 lines; do **not** create `CLAUDE.md`):
  - Overview, directory map, exact commands, architecture boundaries, verification/playtest path, and core invariants.

## Stage 3: Initial Visual / Playable Pass (Gemini Neon)

When the project has a web UI or game visual layer:
- If Claude Opus (or Codex) is leading, delegate to **Gemini Neon** (`antigravity` / `gemini-4-neon`, `thought_level: "medium"`, `role: "implementation"`) following `neon-ui-ux`. If **Gemini Neon** is already leading (fallback mode), execute this pass directly following `neon-ui-ux`:
  - **Full-stack**: Set up clean base design tokens, responsive layout shell, and loading/empty/error primitives.
  - **Game dev**: Wire clean initial HUD/start overlay and, if helpful for quick playtesting, generate 1–2 crisp placeholder sprites/icons via `image-generator`.
  - If web-based and browser checks are appropriate, verify the running app renders cleanly with zero console errors via T3's `preview_*` tools.

## Stage 4: Prove It Works & Land Commit #1 (Active Lead)

1. Run the full verification suite documented in `AGENTS.md` (`typecheck`, `lint`, `test`, `build`) and record observed results.
2. Create a clean initial commit (e.g., `chore: scaffold <project> walking skeleton`).
3. Offer once:
   - Running `pstack`'s `create-verification-skill` to lock in an end-to-end app/game verification skill.
   - Adding a fast repo-local post-edit format/typecheck hook.
4. Hand back a concise summary so subsequent features and mechanics flow straight into `/poteto-mode`.
