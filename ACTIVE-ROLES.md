# Active Model Roster (`ACTIVE-ROLES.md`)

> **Auto-generated from `models.json`** (last evaluated: `2026-12-28`). Run the `model-refresh` skill whenever new frontier models release, then regenerate via `scripts/sync-models.py`.

## Control Plane vs. Worker Plane (Default Effort → Hard / Escalate)

| Role | Primary Target (Default) | Hard / Complex | Escalate Only | Benchmark / Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **`orchestrator`** (Always-On Control Plane (Main Thread)) | `antigravity` / `gemini-4-neon` (`thought_level: "medium"`) | `high` | `xhigh` | Default planner. Check the active session for model limits and availability. |
| **`backend_systems`** (Primary Heavy Backend & Core Systems Coder (Delegated)) | `claudeAgent` / `claude-opus-5-6` (`effort: "medium"`) | `high` | `xhigh` | Backend and core systems. Use high for difficult debugging. |
| **`systems_wingman`** (Small-Task Offload, Swarm Sweeps & Unstick Debugger (Delegated)) | `codex` / `gpt-6.3-astra` (`reasoningEffort: "medium"`, `<220K` ctx) | `high` | `xhigh` | Scoped changes and debugging. Treat the context cap as local policy. |
| **`ui_visual`** (UI/UX, Visual Parity & Frontend Craft (Delegated)) | `antigravity` / `gemini-4-neon` (`thought_level: "medium"`) | `high` | `xhigh` | Use high for detailed visual checks. |
| **`review_audit`** (Adversarial Review, Testing & Deep Audits (Always Fresh Delegated)) | `antigravity` / `gemini-4-neon` (`thought_level: "high"`) | `high` | `xhigh` | Select reviewers against the actual author and permitted providers. |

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

## Ordered fallback candidates

Filter by user permission, model availability and prior attempts. Announce any fallback.

- **`orchestrator`**: `antigravity/gemini-4-neon` (`medium`) → `antigravity/gemini-pro-orchestrator-neon` (`default`) → `antigravity/gemini-helium` (`high`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `codex/gpt-6.3-astra` (`medium`)
- **`backend_systems`**: `claudeAgent/claude-opus-5-6` (`medium`) → `codex/gpt-6.3-astra` (`medium`) → `antigravity/claude-opus-5-5` (`medium`) → `antigravity/gemini-4-neon` (`high`)
- **`systems_wingman`**: `codex/gpt-6.3-astra` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `antigravity/gemini-4-neon` (`medium`)
- **`ui_visual`**: `antigravity/gemini-4-neon` (`medium`) → `antigravity/gemini-4-carbon` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `codex/gpt-6.3-astra` (`medium`)
- **`review_audit`**: `antigravity/gemini-4-neon` (`high`) → `codex/gpt-6.3-astra` (`high`) → `antigravity/claude-opus-5-5` (`medium`) → `claudeAgent/claude-sonnet-5-6` (`medium`) → `antigravity/gemini-4-carbon` (`high`)

## Choosing reviewers and retrying a worker

Use scripts/route.py with permitted providers and the actual author. For high-risk work request two distinct reviewer vendors with --high-risk. Report unavailable seats or a same-vendor second pass explicitly.

## Handoff and recovery

- Save progress in `.agents/handoff.md` after each phase. Confirm that the project ignores this file.
- After 2 failed fixes, try an allowed different vendor. If none is available, state the restriction and recheck the original assumption.
