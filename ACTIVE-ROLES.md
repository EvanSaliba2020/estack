# Active Model Roster (`ACTIVE-ROLES.md`)

> **Auto-generated from `models.json`** (last evaluated: `2026-12-28`). Run the `model-refresh` skill whenever new frontier models release, then regenerate via `scripts/sync-models.py`.

## Current Role Winners (Default Effort → Hard / Escalate)

| Role | Primary Target (Default) | Hard / Complex | Escalate Only | Benchmark Basis |
| :--- | :--- | :--- | :--- | :--- |
| **`lead_systems`** (Lead & Core/Backend Systems) | `claudeAgent` / `claude-opus-5-6` (`effort: "medium"`) | `high` | `xhigh` | FrontierCode 2.0: 56.0% at medium ($1.62) vs 57.6% at xhigh ($3.48); Terminal-Bench 4.1: ~73%; high ($2.20) captures the 59->61 jump. |
| **`systems_wingman`** (Small-Task Offload, Swarm Sweeps & Unstick Debugger) | `codex` / `gpt-6.3-astra` (`reasoningEffort: "medium"`, `<220K` ctx) | `high` | `xhigh` | Strong Terminal-Bench 4.1 (~66-68%) and code migration (~89.6%); pointer-only briefs stay under 272K 2x cliff. |
| **`ui_visual`** (UI/UX, Visual Parity & Frontend Craft) | `antigravity` / `gemini-4-neon` (`thought_level: "medium"`) | `high` | `xhigh` | Medium ($1.90) for UI/prototypes; high ($3.74) for pixel-exact visual-parity. Never use low (44.1 cliff). |
| **`review_audit`** (Adversarial Review, Testing & Deep Audits) | `antigravity` / `gemini-4-neon` (`thought_level: "high"`) | `high` | `xhigh` | High (59.6 Index, $3.74) keeps 97% of xhigh (61.4, ~$7.00) without 158k+ thinking-token bloat. |

## T3 `delegate_task` Exact Target Map

| Alias in `pstack-models.md` | Provider (`providerInstanceId`) | Model ID | Option Key |
| :--- | :--- | :--- | :--- |
| `opus` | `claudeAgent` | `claude-opus-5-6` | `effort` |
| `gpt-6.3-astra` | `codex` | `gpt-6.3-astra` | `reasoningEffort` |
| `claude-opus-5-5` | `antigravity` | `claude-opus-5-5` | `thought_level` |
| `gemini-4-neon` | `antigravity` | `gemini-4-neon` | `thought_level` |
| `sonnet` | `claudeAgent` | `claude-sonnet-5-6` | `effort` |
| `gemini-4-carbon` | `antigravity` | `gemini-4-carbon` | `thought_level` |

## Ordered Fallback Ladders (Authorized on Quota / Unavailability)

Always filter through `orchestrator_capabilities` (`canRunChildTask: true`) and announce a fallback in one line.

- **`lead_systems`**: `claudeAgent/claude-opus-5-6` (`medium`) → `codex/gpt-6.3-astra` (`medium`) → `antigravity/claude-opus-5-5` (`medium`) → `antigravity/gemini-4-neon` (`high`)
- **`systems_wingman`**: `codex/gpt-6.3-astra` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `antigravity/gemini-4-neon` (`medium`)
- **`ui_visual`**: `antigravity/gemini-4-neon` (`medium`) → `antigravity/gemini-4-carbon` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`)
- **`review_audit`**: `antigravity/gemini-4-neon` (`high`) → `codex/gpt-6.3-astra` (`high`) → `antigravity/claude-opus-5-5` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `antigravity/gemini-4-carbon` (`high`)

## High-Risk 2nd Adversary (`interrogate`)

- For auth, billing, destructive migrations, concurrency, or netcode diffs, add `codex` / `gpt-6.3-astra` (`reasoningEffort: "high"`, `<220K` ctx) in parallel with `review_audit`.

## Cross-Vendor Review & Unstick Rules

- **Never self-review**: If the active author belongs to the same vendor as `review_audit.primary`, step down `review_audit.fallbacks` to the first available entry from a **different vendor**.
- **Unstick rule**: After **2 failed fix attempts** on the same bug/gate, bounce a fresh root-cause hunt to `systems_wingman` (or `review_audit` if `systems_wingman` is leading) at `hardEffort` before escalating the same model to `xhigh`/`max`.
