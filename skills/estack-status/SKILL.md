---
name: estack-status
description: >-
  Render a live interactive inline dashboard inside T3 Code showing provider
  availability, the active 5-role estack roster, failover ladders, current repo
  .agents/handoff.md phase progress, and recent EVOLUTION.md entries. Use when
  the user asks for estack status, active roles, provider health, or a stack
  overview.
---

# Live `estack` Dashboard (`estack-status`)

Render a clean, theme-aware status dashboard inline in the current T3 Code thread using `html_preview` and `html_render`.

## Steps

1. **Gather live state** (parallel reads):
   - Call `orchestrator_capabilities` (only if not already called in this thread, or with `refresh: true` if the user asks to refresh provider health).
   - Read `~/.agent-stack/models.json`.
   - Read `~/.agent-stack/EVOLUTION.md` (top ~40 lines for the latest dated upgrade).
   - Check if `.agents/handoff.md` exists in the current workspace and read it if present.

2. **Build a self-contained HTML dashboard** following T3 Code's `html_render` theme rules:
   - Use `:root` theme CSS variables (`--foreground`, `--muted-foreground`, `--card`, `--border`, `--accent`, `--success`, `--warning`, `--destructive`, `--radius`, `--font-sans`, `--font-mono`). No outer background color, no `vh` or `height: 100%`.
   - Include 3 crisp sections:
     1. **Provider Health Strip:** Status pill for each configured provider (`antigravity`, `claudeAgent`, `codex`) showing active / unauthenticated / disabled and runnable model count.
     2. **Active 5-Role Roster Table:** `orchestrator`, `backend_systems`, `systems_wingman`, `ui_visual`, and `review_audit` with primary model, default/hard effort, context caps, and next live failover target.
     3. **Current Project Checkpoint (`.agents/handoff.md`):** Show goal, completed phases, and next exact step if present (or a concise 1-line note if no checkpoint exists yet in this folder).

3. **Preview and render inline**:
   - Call `html_preview` to verify layout and capture exact `contentHeight`.
   - Call `html_render` with that exact `height` and title `"estack Live Status"`.
   - Keep the text reply below the dashboard to 1–2 lines (never restate the whole dashboard).
