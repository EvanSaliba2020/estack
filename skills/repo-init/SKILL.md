---
name: repo-init
description: >-
  Bootstrap any new or existing full-stack or game-dev repository with a single
  canonical local AGENTS.md read natively by Claude Code, Antigravity (Gemini),
  and Codex, including engine-aware verification commands and optional per-repo
  verification skills or hooks. Use when starting a new project or onboarding an
  existing repo into the global dev stack.
---

# Repo Bootstrap (`repo-init`)

Create a single concise, accurate repo-local `AGENTS.md` shared by **Claude Code**, **Antigravity (Gemini)**, and **Codex**.

## Steps

1. **Inspect the repository** (read-only first):
   - Check top-level files (`package.json`, `pnpm-lock.yaml`/`bun.lock`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `project.godot`, `*.csproj`/`Assets/`, `Makefile`, `docker-compose*`, `vercel.json`, `fly.toml`, `netlify.toml`, `.github/workflows/*`).
   - Classify the repo: **full-stack**, **game dev**, or **hybrid**, and determine its deployment target (default compatible web apps to **Vercel** unless another host is already configured or the app requires stateful/native hosting).
   - Detect exact runnable commands for: `dev`, `build`, `typecheck`, `lint`, `test` (unit/integration/E2E), and DB migrations if present.
   - **Game-dev detection**: check for web engines (`three`, `phaser`, `pixi.js`, `babylonjs`, `kaplay`/`kaboom`, Canvas/WebGL), Godot (`project.godot` → `godot --headless --quit` / GUT/GdUnit), Bevy/Rust (`Cargo.toml` → `cargo test` / `cargo clippy`), or Unity (`*.csproj` / `ProjectSettings/`). Note how simulation/state can be tested headlessly and how a playable build runs.
   - Check if `AGENTS.md`, `GEMINI.md`, or `CLAUDE.md` already exist; preserve existing project-specific wisdom when merging.

2. **Write `AGENTS.md` at the repo root** (keep under ~120 lines):
   - **Overview**: 2–3 sentences on what the project is and its runtime stack.
   - **Directory Map**: Key folders (backend/API, frontend/UI, shared types, game simulation vs. render/assets, tests).
   - **Commands**: Exact copy-pasteable commands for dev server, build, typecheck, lint, test, migrations, and (for games) headless simulation tests or playable build launch.
   - **Architecture & Boundaries**: Data flow, state management, auth model, or game loop / fixed-timestep / scene structure.
   - **Deployment**: Target host (**Vercel** by default for compatible web apps, with build/output settings, `.env.example` vars, and `@vercel/analytics` Web Analytics wired at the app root—installing it if missing on a Vercel-targeted web app—or rationale if another/non-serverless host applies).
   - **Verification & Playtest Path**: How agents prove changes work (API/DB tests, T3 `preview_*` browser checks for web apps & web games, or headless sim ticks for native engines).
   - **Repo-Specific Invariants**: Non-obvious gotchas, forbidden patterns, or performance/frame-budget constraints.

3. **Ensure `.agents/handoff.md` is gitignored & handle `CLAUDE.md` only if one already exists**:
   - Add `.agents/handoff.md` to `.gitignore` (if not already ignored) so local orchestration checkpoints never pollute PRs.
   - **New repos / no `CLAUDE.md`**: Do **not** create `CLAUDE.md`. Claude Code reads `AGENTS.md` natively when no `CLAUDE.md` is present.
   - **Existing `CLAUDE.md`**: Because Claude Code prioritizes `CLAUDE.md` over `AGENTS.md` when both exist, either consolidate its contents into `AGENTS.md` (if safe to remove `CLAUDE.md`) or add `@AGENTS.md` to the top of `CLAUDE.md`.

4. **Verify, Wire T3 Project & Offer Next-Level Tooling**:
   - Run the cheapest read-only check (e.g., `typecheck` or `lint`) to confirm documented commands work.
   - **T3 Code project wiring (when running inside T3 Code):** Check `t3_project_list` for the current repo; if found, offer or update via `t3_project_update` to set `defaultModelSelection` to the active `orchestrator` (`~/.agent-stack/models.json`) and register 1-click toolbar `scripts` (`dev`, `test`, `lint`, `build`, plus `runOnWorktreeCreate: true` for dependency install).
   - Offer (once, concisely) two optional repo-local upgrades if missing:
     1. Running `pstack`'s `create-verification-skill` to teach agents how to drive this specific app or game end-to-end.
     2. Opting the repo into `estack`'s fast cross-harness post-edit auto-verify hook (`hooks/verify-fast.py`) by running `python3 ~/.agent-stack/scripts/setup-verify-hook.py .` (creates `.agents/verify-fast.json` with typecheck/lint checks under a shared timeout that feed compiler errors directly back to coding workers before review).
