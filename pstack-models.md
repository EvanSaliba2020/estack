# AUTO-GENERATED from models.json by scripts/sync-models.py — do not hand-edit.
# Last evaluated: 2026-12-28
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model.
# A value `<model> <effort>`, such as `opus medium`, works natively in Claude Code's `Agent` tool.
# Inside T3 Code, read ~/.agent-stack/t3-pstack-adapter.md and ~/.agent-stack/ACTIVE-ROLES.md: cross-vendor roles MUST run via `delegate_task`.
# defaults: 3
# budget: medium (high)
feature, refactoring: opus medium
bug-fix: opus high
perf-issue: opus high
hillclimb: opus high
judgment and prose: gemini-pro-orchestrator-neon default
arena runners: opus medium, gpt-6.3-astra medium, gemini-4-neon high
arena cross-judge pool: gemini-4-neon high, gpt-6.3-astra high, opus high
swarm workers: gpt-6.3-astra medium
interrogate reviewers: gemini-4-neon high
