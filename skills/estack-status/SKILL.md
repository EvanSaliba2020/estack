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

1. Use the current `orchestrator_capabilities` result to list each provider's `id`, `live` (enabled for delegation), and confirmed model IDs in `models`. Omit unobserved providers. A short catalog is partial. Include `capped: true` for a reported quota failure and `lastSuccess` only for an observed successful request. Enabled status does not establish remaining quota.
2. Run `python3 ~/.agent-stack/scripts/render-status.py --workspace . --providers '<JSON array>' --out /tmp/estack-status.html` with the observed data. Pass any user restrictions as comma-separated provider, vendor or model IDs to `--exclude`. For a Codex-only session, exclude every other provider. With no data the renderer shows unknown. The simulator uses the same resolver as the adapter. Select the actual author to inspect high-risk reviewer choices.

3. **Preview and render inline:**
   - Call `html_preview({ path: "/tmp/estack-status.html" })` to verify layout and capture exact `contentHeight`.
   - Call `html_render({ path: "/tmp/estack-status.html", title: "estack Live Status", height: <contentHeight> })`.
   - Keep any text below the dashboard to 1–2 short lines (do not restate the card).
