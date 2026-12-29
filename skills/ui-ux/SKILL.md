---
name: ui-ux
description: >-
  UI/UX implementation and polish playbook for the active `ui_visual` model
  (see ~/.agent-stack/ACTIVE-ROLES.md) covering web frontends, responsive
  layouts, design systems, accessibility, T3 shared browser checks, and game
  HUD/menus/placeholder visual assets. Use when building or refining user
  interfaces or visual presentation.
---

# UI/UX & Visual Craft (`ui-ux`)

Executed by a fresh, scoped **`ui_visual`** worker from `~/.agent-stack/ACTIVE-ROLES.md` (at highest available thinking level for Gemini—`xhigh` on `gemini-4-neon`, `high` on `gemini-4-carbon`—and `xhigh` on Claude/Codex fallbacks). When coordinated from an orchestrator thread, always route multi-file UI/visual tracks through `scripts/route.py ui_visual` + `delegate_task`—even when `ui_visual` resolves to the same model as the main thread—unless the user requested solo work or the edit is a tiny 1-file tweak. Deliver clean, responsive, accessible UI/UX while respecting the lead agent's backend/simulation contracts.

## Steps

1. **Match the Existing Design System**:
   - Inspect existing styling conventions (Tailwind, CSS modules, component library, design tokens, theme variables, or game UI framework) before creating new primitives.
   - Reuse shared components and tokens; avoid one-off inline styling hacks.

2. **Cover All Interaction States**:
   - Implement **loading** (skeleton/spinner without layout shift), **empty** (helpful next action), **error** (recoverable, clear messaging), and **disabled/submitting** states.
   - Ensure keyboard navigation, visible focus states, semantic HTML/ARIA, and responsive layout across desktop and mobile breakpoints.

3. **Game UI & Visual Iteration** (when working on game dev):
   - Keep HUD/menu rendering decoupled from simulation state (read snapshots rather than mutating simulation internals directly).
   - Prioritize readability at a glance (contrast, hierarchy, clear feedback cues, input hints).
   - When placeholder sprites, icons, tilesets, or UI concept mockups unblock iteration, generate crisp assets using the image generator subagent (if available) and document their paths cleanly.

4. **Verify**:
   - Run the frontend/project typecheck, lint, and build commands from `AGENTS.md`.
   - When browser verification is requested, inspect the running page via T3 Code's `preview_*` tools: check console errors, responsive layout, and interactive flows, then close any tab you opened unless the user is using it.

5. **Handback**:
   - Return modified file paths, states verified, any visual/UX trade-offs made, and exact verification command results.
