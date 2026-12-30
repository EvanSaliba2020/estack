# AUTO-GENERATED from models.json by scripts/sync-models.py — do not hand-edit.
# Last evaluated: 2026-12-30
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model.
# A value `<model> <effort>`, such as `opus medium`, works natively in Claude Code's `Agent` tool.
# Inside T3 Code, read ~/.agent-stack/t3-pstack-adapter.md and ~/.agent-stack/ACTIVE-ROLES.md: cross-vendor roles MUST run via `delegate_task`.
# defaults: 3
# budget: medium (high)
feature, refactoring: opus xhigh
bug-fix: opus xhigh
perf-issue: opus xhigh
hillclimb: opus xhigh
judgment and prose: gemini-4-neon medium
arena runners: opus xhigh, gpt-6.3-astra xhigh, gemini-4-neon xhigh
arena cross-judge pool: gemini-4-neon high, gpt-6.3-astra xhigh, opus xhigh
swarm workers: gpt-6.3-astra xhigh
interrogate reviewers: gemini-4-neon high
