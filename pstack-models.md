# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model.
# A value `<model> <effort>`, such as `opus medium`, works natively in Claude Code's `Agent` tool (`model` + `effort`).
# Inside T3 Code, read ~/.agent-stack/t3-pstack-adapter.md: cross-vendor roles (`gemini-4-neon`, `gpt-6.3-astra`) MUST run via `delegate_task` rather than falling back to `inherit-parent`.
# Tuned for peak performance-per-token (~40-55% lower token burn vs xhigh); escalate one tier only on failure/loops or critical security/architecture runs.
# defaults: 3
# budget: medium (high)
feature, refactoring: opus medium
bug-fix: opus high
perf-issue: opus high
hillclimb: opus high
judgment and prose: opus medium
arena runners: opus medium, gpt-6.3-astra medium, gemini-4-neon high
arena cross-judge pool: gemini-4-neon high, gpt-6.3-astra high, opus high
swarm workers: gpt-6.3-astra medium
interrogate reviewers: gemini-4-neon high
