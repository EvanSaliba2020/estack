# Global engineering rules (`~/.agent-stack/RULES.md`)

Shared rules across Claude Code, Antigravity (Gemini), and Codex inside T3 Code. Repo-local `AGENTS.md` files override or extend these rules.

## Workflow and dynamic roster

- Use verbatim `pstack` (`poteto-mode`, 22 playbooks, 24 principles, `interrogate`, `arena`, `tdd`, `unslop`, `no-comments`, `statechart`, `benchmark-checklist`, `create-verification-skill`) for non-trivial work.
- Read `~/.agent-stack/ACTIVE-ROLES.md` (generated from `models.json`) and `~/.agent-stack/t3-pstack-adapter.md` before delegating in T3 Code. Call `orchestrator_capabilities` once per thread to verify active providers.
- Run the main thread as `orchestrator` (thin control plane) and dispatch fresh scoped `delegate_task` workers for `backend_systems`, `systems_wingman`, `ui_visual`, and `review_audit`. Keep delegation flat (no nested worker chains).
- Start at each role's `defaultEffort` or `hardEffort` from `ACTIVE-ROLES.md`. Never default to `max` or `ultra`. Respect `contextSoftCapTokens` with pointer-only `file:line` briefs.
- If a worker hits a quota or availability limit, announce the failover in one line and step once down that role's ladder in `ACTIVE-ROLES.md`. Never self-review: rotate `review_audit` to a different vendor than the author.
- After 2 failed fix attempts on the same bug or gate, bounce a fresh root-cause hunt to a different vendor before escalating effort.
- Update `.agents/handoff.md` (gitignored) after every completed phase and before pausing so any fresh thread can resume cleanly.
- Pair `model-refresh` and `stack-radar` with `/no-prose` and `/correct` to delete rules that newer models outgrow.

## Guardrails

- **Full-stack:** Keep shared types synced across database schema, API boundary, and UI. Handle loading, empty, error, and happy states explicitly. Never weaken auth or validation to pass tests.
- **Game dev (when applicable):** Build a playable vertical slice first. Keep simulation logic deterministic and separate from rendering and input for headless testing. Respect fixed-timestep math and avoid hot-loop allocations.

## Overlay skills

- `estack-status`: Render the interactive T3 Code status dashboard.
- `model-refresh`: Benchmark new frontier models and update `models.json`.
- `stack-radar`: Check upstream `pstack`, tool releases, and workflow trends; log decisions in `EVOLUTION.md`.
- `new-project` / `repo-init`: Scaffold a new repo or onboard an existing repo with a single `AGENTS.md` and T3 project scripts.
- `ui-ux` / `deep-audit`: Frontend craft (`ui_visual`) and security, performance, accessibility, or architecture audits (`review_audit`).
