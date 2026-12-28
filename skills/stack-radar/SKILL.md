---
name: stack-radar
description: >-
  Audit upstream pstack updates, T3 Code / Claude Code / Antigravity / Codex
  harness releases, and emerging agentic software engineering trends, then
  triage findings into Adopt Now, Test via /eval, or Pass while pruning
  obsolete rules. Use periodically or when checking if estack is falling behind
  new AI development practices.
---

# Ecosystem & Trend Radar (`stack-radar`)

Keep `estack` ahead of genuine AI and agentic engineering breakthroughs without accumulating hype-driven bloat. Read `~/.agent-stack/EVOLUTION.md` first so you never re-propose already-settled decisions.

## Steps

### 1. Check Upstream `pstack` & Harness Changelogs

1. **Upstream `pstack` (read-only check):**
   - Run `git -C ~/.agent-stack/upstream-pstack fetch --quiet` and inspect `git -C ~/.agent-stack/upstream-pstack log --oneline HEAD..origin/main` (if any new commits exist, highlight newly added skills, playbook changes, or harness fixes).
2. **Harness & Protocol Releases (`search_web`):**
   - Check recent updates since the last entry in `EVOLUTION.md` across:
     - **Claude Code**, **Antigravity (AGY)**, **Codex CLI**, and **T3 Code** (new hook events, native subagent/worktree/compaction features, `AGENTS.md` / `SKILL.md` spec updates).
     - **Open agent standards**: `agentskills.io`, MCP protocol updates, sandbox & verification tooling.

### 2. Scan Emerging Agentic Engineering Trends (High-Signal Only)

Search primary engineering sources (Anthropic, Google DeepMind/Antigravity, OpenAI engineering blogs, respected open-source dev harnesses, formal/automated verification practices):
- Ignore vague prompt-hacking hype or duplicate frameworks that reinvent what T3 Code or `pstack` already do natively.
- Focus on concrete breakthroughs in: context management, multi-agent coordination, deterministic hooks, verification/evals, browser/UI automation, and token-efficiency patterns.

### 3. Prune-on-Upgrade Check (Anti-Bloat)

Audit `~/.agent-stack/RULES.md`, `t3-pstack-adapter.md`, and `skills/` through the lens of `pstack`'s **`no-prose`** and **`correct`** skills:
- Flag any rule that newer frontier models already follow reliably without prompting (candidates for deletion or blinded `/eval` ablation).
- Flag any repeated prose guardrail that should be moved into a deterministic hook or script (`hooks/safety-guard.py`, `scripts/sync-models.py`).

### 4. Triage Into 3 Actionable Buckets

Present a tight 1-page **Radar Digest** grouped into:
1. **Adopt Now** — Clear win, low complexity, zero bloat (include exact proposed diff/files).
2. **Test First (`/eval` or `/prototype`)** — Promising trend that must prove measurable improvement before entering `RULES.md`.
3. **Prune / Simplify** — Stale rules or wrappers to remove or convert into deterministic hooks.
4. **Pass** — Trends deliberately skipped and why (one line each).

### 5. Confirm, Apply & Log

- **Never mutate `~/.agent-stack/` silently**—wait for user approval on which items to adopt or prune.
- On approval:
  1. Apply accepted updates (and run `~/.agent-stack/update-pstack.sh` if upstream `pstack` updates were approved, or `./install.sh` otherwise).
  2. Append a dated entry to `~/.agent-stack/EVOLUTION.md` recording what was adopted, pruned, and passed.
  3. Offer to commit and push to the user's `estack` GitHub repo.
