---
name: deep-audit
description: >-
  Deep standalone audit playbook run by a `review_audit` route
  model other than Gemini Neon (see ~/.agent-stack/ACTIVE-ROLES.md) covering security, performance, accessibility,
  architecture health, dependencies, and game frame-budget profiling. Use when
  auditing a codebase or subsystem and producing a prioritized remediation plan.
---

# Deep Codebase Audit (`deep-audit`)

Use `scripts/route.py review_audit` with the actual author, permitted providers and `--exclude antigravity/gemini-4-neon` when delegation is allowed: Neon is reserved for orchestration and code change review. Disclose reduced independence for a same-vendor review. Conduct a thorough, evidence-backed audit of a codebase or subsystem and hand back a prioritized action plan ready for execution.

## Scope Selection

Clarify or infer the audit lens (default to **Security + Performance + Reliability** if unspecified):
- **Security**: Auth/RBAC boundaries, IDOR, input validation, secret handling, dependency CVEs, SSRF/XSS/SQLi/CSRF, unsafe file or shell usage.
- **Performance (Full-Stack)**: Slow/N+1 DB queries, missing indexes, bundle bloat, unnecessary re-renders, caching gaps, waterfalls.
- **Performance (Game Dev)**: Hot-loop allocations, draw-call/batching bottlenecks, asset loading/unloading, physics step stability, memory leaks across scene transitions.
- **UI/UX & Accessibility**: Keyboard traps, contrast/ARIA gaps, broken responsive layouts, inconsistent state handling.
- **Architecture & Maintainability**: Circular dependencies, leaky abstractions, dead code, missing test safety nets.

## Steps

1. **Map the Attack / Execution Surface**:
   - Read `AGENTS.md` and identify entry points, data stores, external integrations, or core simulation modules.
   - For large repos, fan out read-only subagents (or a workflow) by subsystem so each area gets deep inspection without cluttering context.
2. **Gather Concrete Evidence**:
   - Inspect real code paths, run read-only static checks (`npm audit`, typecheck, linter, bundle analyzer, profiling scripts where available).
   - Never speculate without citing exact file paths and symbols.
3. **Visualize Metrics When Helpful**:
   - If the audit involves quantitative trends or comparisons (bundle breakdown, query timings, frame-time distributions, issue counts by module), render an interactive chart via `html_preview` + `html_render`.
4. **Deliver an Actionable Remediation Backlog**:
   - Rank issues **P0 (Critical)** → **P3 (Low)** with impact, effort (`S`/`M`/`L`), exact `file:line`, and recommended fix.
   - Group fixes into logical slices so **`orchestrator`** can dispatch them cleanly to **`backend_systems`**, **`systems_wingman`**, and **`ui_visual`** via `poteto-mode`.
