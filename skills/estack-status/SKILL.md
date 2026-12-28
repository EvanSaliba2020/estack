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

Generate and render an animated, interactive inline dashboard inside T3 Code using `~/.agent-stack/scripts/render-status.py`, `html_preview`, and `html_render`.

## Steps

1. **Check live providers:**
   - Use `orchestrator_capabilities` (already called in this thread, or call with `refresh: true` if the user asks to refresh provider health) to build the JSON array of `{id, name, live}` for `antigravity`, `claudeAgent`, and `codex` (where `live` is `canRunChildTask === true`).

2. **Generate the interactive HTML dashboard:**
   - Run `~/.agent-stack/scripts/render-status.py`:
     ```bash
     python3 ~/.agent-stack/scripts/render-status.py \
       --workspace "$(pwd)" \
       --providers '[{"id":"antigravity","name":"Antigravity","live":true},{"id":"claudeAgent","name":"Claude Code","live":true},{"id":"codex","name":"Codex","live":true}]' \
       --out /tmp/estack-status.html
     ```
     *(Replace each `live` boolean with the real `canRunChildTask` status from step 1.)*

3. **Preview and render inline:**
   - Call `html_preview({ path: "/tmp/estack-status.html" })` to verify layout and capture exact `contentHeight`.
   - Call `html_render({ path: "/tmp/estack-status.html", title: "estack Live Status", height: <contentHeight> })`.
   - Keep any text below the dashboard to 1–2 short lines (do not restate the card).
