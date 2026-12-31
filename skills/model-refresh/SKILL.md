---
name: model-refresh
description: >-
  Evaluate newly released or updated frontier models across Claude, Codex, and
  Antigravity (Gemini), research current coding/UI/review benchmarks and Pareto
  token-saving effort curves, and propose an updated models.json roster so
  estack always assigns the strongest model to each role. Use when a new model
  releases, on a periodic model audit, or when asking "should we switch models?"
---

# Model Roster Refresh (`model-refresh`)

Keep `estack` automatically aligned with the best-performing, most token-efficient frontier model for all 5 capability roles (`orchestrator`, `backend_systems`, `systems_wingman`, `ui_visual`, `review_audit`)—without ever hand-editing multiple rule files.

## Steps

### 1. Discover Live Models & Load Current Roster

1. Call `orchestrator_capabilities(refresh: true)` to enumerate every authenticated, runnable provider, model ID, and exact effort/thinking option key (`effort`, `reasoningEffort`, `thought_level`).
2. Read `~/.agent-stack/models.json`, `~/.agent-stack/EVOLUTION.md`, and run `python3 ~/.agent-stack/scripts/telemetry.py summary` (if any events exist) to inspect real-world failover counts, cross-vendor bug catches, unstick assists, and `/arena` winners on the user's own repos, noting:
   - `lastEvaluated` date and currently assigned `primary` + `fallbacks` per role.
   - Newly available models in `orchestrator_capabilities` not yet in `models.json`, plus any assigned models now unavailable or deprecated.

Check coverage, missing IDs, unknown outcomes and conflicts before using the scorecard. It covers logged attempts only. Do not use sparse data or model benchmark scores to claim whole-workflow savings. Respect provider restrictions during any trials.

### 2. Research Independent Benchmarks & Effort Pareto Curves

For every candidate frontier model (new releases + incumbents), search independent benchmarks (`search_web`):
- **Control plane (`orchestrator`)**: Context window size, cached-input pricing, quota headroom, latency, and multi-step planning reliability (must not stall mid-project).
- **Heavy coding & wingman (`backend_systems` & `systems_wingman`)**: Terminal-Bench, SWE-bench / FrontierCode, Artificial Analysis Coding Agent Index & Intelligence Index, and per-task token cost across effort levels (`low`/`medium`/`high`/`xhigh`/`max`).
- **UI/UX & multimodal craft (`ui_visual`)**: WebDev / design fidelity, visual/multimodal accuracy, and interactive latency at `medium` vs `high`.
- **Adversarial review & audits (`review_audit`)**: Bug-detection/security evals, long-context fidelity, and thinking-token verbosity traps.
- **Pricing cliffs & quirks**: Check for long-context tier cliffs (e.g., 2× pricing above a token threshold), separate third-party quota pools, or steep `low` quality cliffs.

### 3. Enforce Stack Invariants

When ranking candidates into the 5 roles:
- **Control-plane resilience**: `orchestrator.primary` must prioritize high quota headroom, large context, and low cached-input burn to reduce interruptions.
- **Gemini quota limit**: `gemini-4-neon` belongs in `orchestrator` and `review_audit` only, whatever its benchmarks, unless the user lifts this.
- **Cross-vendor review invariant (`requireCrossVendorReview: true`)**: `review_audit.primary` MUST be a **different vendor** from `backend_systems.primary`.
- **Cross-vendor wingman preference**: Prefer a **different vendor** from `backend_systems` for `systems_wingman` (for unstick debugging and true 3-vendor `arena` runs).
- **Pareto effort rule (`neverDefaultMaxEffort: true`)**: Pick the knee of the performance-vs-cost curve (`defaultEffort` for everyday work, `hardEffort` for hard bugs/reviews, `escalateEffort` only on failure). Never default to `max` or `ultra`.
- **No Claude Sonnet defaults (`neverDefaultClaudeSonnet: true`)**: Never assign Claude Sonnet as a primary or fallback model for any role; always use Claude Opus for Anthropic / `claudeAgent` slots.
- **Close-call tiebreaker**: If two models are within ~2–3% on public benchmarks for a role, offer to run a blinded head-to-head `/arena` bakeoff on a real task from the user's repo before swapping.

### 4. Present Findings & Ask for Confirmation

1. When comparing 2+ models across effort tiers or benchmarks, render a clean visual comparison chart via `html_preview` → `html_render`.
2. Show a concise **Before → After** table for any role that changes (model, effort tier, benchmark delta, estimated token-cost impact, and any new context-cap guardrails).
3. Note any older rules in `RULES.md` that the stronger models may no longer need (offer a quick `/no-prose` prune pass).
4. **Always confirm with the user before writing** unless they explicitly asked to auto-apply.

### 5. Apply, Regenerate, Log & Sync

Once approved:
1. Update `~/.agent-stack/models.json` (including `lastEvaluated` and concise `notes` with benchmark citations).
2. Append a dated summary entry to `~/.agent-stack/EVOLUTION.md`.
3. Run:
   ```bash
   python3 ~/.agent-stack/scripts/sync-models.py ~/.agent-stack
   ~/.agent-stack/install.sh
   ```
   This validates entries and stages both outputs with rollback on write errors. Check `pstack-models.md` and `ACTIVE-ROLES.md` using `python3 ~/.agent-stack/scripts/doctor.py` after syncing.
4. Offer to commit and push the updated files to the user's `estack` GitHub repo.
