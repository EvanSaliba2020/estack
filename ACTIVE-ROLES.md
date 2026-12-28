# Active Model Roster (`ACTIVE-ROLES.md`)

> **Auto-generated from `models.json`** (last evaluated: `2026-12-28`). Run the `model-refresh` skill whenever new frontier models release, then regenerate via `scripts/sync-models.py`.

## Control Plane vs. Worker Plane (Default Effort → Hard / Escalate)

| Role | Primary Target (Default) | Hard / Complex | Escalate Only | Benchmark / Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **`orchestrator`** (Always-On Control Plane (Main Thread)) | `antigravity` / `gemini-4-neon` (`thought_level: "medium"`) | `high` | `xhigh` | 1M context + 95% cached-input discount + high native Gemini quota headroom (or select Orchestrator (Neon) in T3 UI for Neon planner + Helium executor). Keeps Opus/Codex strictly on fresh scoped delegate_task bursts. |
| **`backend_systems`** (Primary Heavy Backend & Core Systems Coder (Delegated)) | `claudeAgent` / `claude-opus-5-6` (`effort: "medium"`) | `high` | `xhigh` | FrontierCode 2.0: 56.0% at medium ($1.62) vs 57.6% at xhigh ($3.48); Terminal-Bench 4.1: ~73%; high ($2.20) captures the 59->61 jump. |
| **`systems_wingman`** (Small-Task Offload, Swarm Sweeps & Unstick Debugger (Delegated)) | `codex` / `gpt-6.3-astra` (`reasoningEffort: "medium"`, `<220K` ctx) | `high` | `xhigh` | Strong Terminal-Bench 4.1 (~66-68%) and code migration (~89.6%); pointer-only briefs stay under 272K 2x cliff. |
| **`ui_visual`** (UI/UX, Visual Parity & Frontend Craft (Delegated)) | `antigravity` / `gemini-4-neon` (`thought_level: "medium"`) | `high` | `xhigh` | Medium ($1.90) for UI/prototypes; high ($3.74) for pixel-exact visual-parity. Never use low (44.1 cliff). |
| **`review_audit`** (Adversarial Review, Testing & Deep Audits (Always Fresh Delegated)) | `antigravity` / `gemini-4-neon` (`thought_level: "high"`) | `high` | `xhigh` | High (59.6 Index, $3.74) keeps 97% of xhigh (61.4, ~$7.00) without 158k+ thinking-token bloat. |

## T3 `delegate_task` Exact Target Map

| Alias in `pstack-models.md` | Provider (`providerInstanceId`) | Model ID | Option Key |
| :--- | :--- | :--- | :--- |
| `gemini-4-neon` | `antigravity` | `gemini-4-neon` | `thought_level` |
| `gemini-pro-orchestrator-neon` | `antigravity` | `gemini-pro-orchestrator-neon` | *(none)* |
| `gemini-helium` | `antigravity` | `gemini-helium` | `thought_level` |
| `sonnet` | `claudeAgent` | `claude-sonnet-5-6` | `effort` |
| `gpt-6.3-astra` | `codex` | `gpt-6.3-astra` | `reasoningEffort` |
| `opus` | `claudeAgent` | `claude-opus-5-6` | `effort` |
| `claude-opus-5-5` | `antigravity` | `claude-opus-5-5` | `thought_level` |
| `gemini-4-carbon` | `antigravity` | `gemini-4-carbon` | `thought_level` |

## Ordered Live Failover Ladders (Authorized on Quota / Unavailability)

Always filter through `orchestrator_capabilities` (`canRunChildTask: true`) and announce a fallback in one line.

- **`orchestrator`**: `antigravity/gemini-4-neon` (`medium`) → `antigravity/gemini-pro-orchestrator-neon` (`default`) → `antigravity/gemini-helium` (`high`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `codex/gpt-6.3-astra` (`medium`)
- **`backend_systems`**: `claudeAgent/claude-opus-5-6` (`medium`) → `codex/gpt-6.3-astra` (`medium`) → `antigravity/claude-opus-5-5` (`medium`) → `antigravity/gemini-4-neon` (`high`)
- **`systems_wingman`**: `codex/gpt-6.3-astra` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `antigravity/gemini-4-neon` (`medium`)
- **`ui_visual`**: `antigravity/gemini-4-neon` (`medium`) → `antigravity/gemini-4-carbon` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`)
- **`review_audit`**: `antigravity/gemini-4-neon` (`high`) → `codex/gpt-6.3-astra` (`high`) → `antigravity/claude-opus-5-5` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `antigravity/gemini-4-carbon` (`high`)

## High-Risk 2nd Adversary (`interrogate`)

- For auth, billing, destructive migrations, concurrency, or netcode diffs, add `codex` / `gpt-6.3-astra` (`reasoningEffort: "high"`, `<220K` ctx) in parallel with `review_audit`.

## Fault-Tolerance, Review Diversity & Unstick Rules

- **Disk checkpoint (`.agents/handoff.md`)**: Orchestrator updates `.agents/handoff.md` (gitignored) after every completed phase and before pausing so any fresh thread can resume in 10 seconds.
- **Never self-review**: If the worker that authored the code belongs to the same vendor as `review_audit.primary`, step down `review_audit.fallbacks` to the first available entry from a **different vendor**.
- **Unstick rule**: After **2 failed fix attempts** on the same bug/gate, bounce a fresh root-cause hunt to `systems_wingman` (or `review_audit` if `systems_wingman` is authoring) at `hardEffort` before escalating the same model to `xhigh`/`max`.
