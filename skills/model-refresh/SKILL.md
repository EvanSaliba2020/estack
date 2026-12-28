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

Keep `estack` automatically aligned with the best-performing, most token-efficient frontier model for each capability role (`lead_systems`, `systems_wingman`, `ui_visual`, `review_audit`)—without ever hand-editing multiple rule files.

## Steps

### 1. Discover Live Models & Load Current Roster

1. Call `orchestrator_capabilities(refresh: true)` to enumerate every authenticated, runnable provider, model ID, and exact effort/thinking option key (`effort`, `reasoningEffort`, `thought_level`).
2. Read `~/.agent-stack/models.json` and note:
   - `lastEvaluated` date
   - Currently assigned `primary` and `fallbacks` per role
   - Newly available models in `orchestrator_capabilities` not yet in `models.json`, plus any assigned models that are now unavailable/deprecated.

### 2. Research Independent Benchmarks & Effort Pareto Curves

For every candidate frontier model (new releases + current incumbents), search independent benchmarks (`search_web`):
- **Agentic coding & systems (`lead_systems` & `systems_wingman`)**: Terminal-Bench, SWE-bench / FrontierCode, Artificial Analysis Coding Agent Index & Intelligence Index, and per-task token cost across effort levels (`low`/`medium`/`high`/`xhigh`/`max`).
- **UI/UX & multimodal craft (`ui_visual`)**: WebDev / Design benchmarks, visual/multimodal accuracy, and interactive latency at `medium` vs `high`.
- **Adversarial review & analysis (`review_audit`)**: Bug-detection/security evals, long-context fidelity, and thinking-token verbosity traps.
- **Pricing cliffs & quirks**: Check for long-context tier cliffs (e.g., 2× pricing above a token threshold), separate third-party quota pools, or steep `low` quality cliffs.

### 3. Enforce Stack Invariants

When ranking candidates into the 4 roles:
- **Cross-vendor review invariant (`requireCrossVendorReview: true`)**: `review_audit.primary` MUST be a **different vendor** from `lead_systems.primary`.
- **Cross-vendor wingman preference**: Prefer a **different vendor** from `lead_systems` for `systems_wingman` (so unstick debugging and `arena` get true multi-vendor diversity).
- **Pareto effort rule (`neverDefaultMaxEffort: true`)**: Pick the knee of the performance-vs-cost curve (`defaultEffort` for everyday work, `hardEffort` for hard bugs/reviews, `escalateEffort` only on failure). Never default to `max` or `ultra`.
- **Close-call tiebreaker**: If two models are within ~2–3% on public benchmarks for a role, offer to run a blinded head-to-head `/arena` bakeoff on a real task from the user's repo before swapping.

### 4. Present Findings & Ask for Confirmation

1. When comparing 2+ models across effort tiers or benchmarks, render a clean visual comparison chart via `html_preview` → `html_render`.
2. Show a concise **Before → After** table for any role that changes (model, effort tier, benchmark delta, estimated token-cost impact, and any new context-cap guardrails).
3. **Always confirm with the user before writing** unless they explicitly asked to auto-apply.

### 5. Apply, Regenerate & Sync

Once approved:
1. Update `~/.agent-stack/models.json` (including `lastEvaluated` and concise `notes` with benchmark citations).
2. Run:
   ```bash
   python3 ~/.agent-stack/scripts/sync-models.py ~/.agent-stack
   ~/.agent-stack/install.sh
   ```
   This validates invariants and atomically regenerates `pstack-models.md` and `ACTIVE-ROLES.md` across Antigravity, Claude Code, and Codex.
3. Offer to commit and push the updated `models.json`, `pstack-models.md`, and `ACTIVE-ROLES.md` to the user's `estack` GitHub repo.
