#!/usr/bin/env bash
set -euo pipefail

STACK_DIR="${AGENT_STACK_DIR:-$HOME/.agent-stack}"
AGENTS_SHARED_DIR="$HOME/.agents"
GEMINI_CONFIG_DIR="$HOME/.gemini/config"
CLAUDE_DIR="$HOME/.claude"
CODEX_DIR="$HOME/.codex"

echo "Uninstalling estack links and hooks pointing to: $STACK_DIR"

remove_link_if_estack() {
  local dest="$1"
  local label="$2"
  if [[ -L "$dest" ]]; then
    local target
    target="$(readlink "$dest")"
    if [[ "$target" == "$STACK_DIR"* ]]; then
      rm "$dest"
      echo "  [$label] Removed link $dest"
    fi
  fi
}

prune_estack_skills() {
  local label="$1"
  local dest_skills_dir="$2"
  [[ -d "$dest_skills_dir" ]] || return 0
  local count=0
  for link in "$dest_skills_dir"/*; do
    [[ -L "$link" ]] || continue
    local target
    target="$(readlink "$link")"
    if [[ "$target" == "$STACK_DIR/"* ]]; then
      rm "$link"
      count=$((count + 1))
    fi
  done
  echo "  [$label] Removed $count estack skill links from $dest_skills_dir"
}

# 1. Shared pstack-models.md
remove_link_if_estack "$AGENTS_SHARED_DIR/pstack-models.md" "Shared"

# 2. Antigravity
remove_link_if_estack "$GEMINI_CONFIG_DIR/AGENTS.md" "Antigravity"
remove_link_if_estack "$GEMINI_CONFIG_DIR/plugins/pstack" "Antigravity"

# 3. Claude Code
remove_link_if_estack "$CLAUDE_DIR/rules/pstack-models.md" "Claude Code"
prune_estack_skills "Claude Code" "$CLAUDE_DIR/skills"
for agent_link in "$CLAUDE_DIR"/agents/*.md; do
  [[ -L "$agent_link" ]] || continue
  remove_link_if_estack "$agent_link" "Claude Code"
done

# 4. Codex
remove_link_if_estack "$CODEX_DIR/AGENTS.md" "Codex"
prune_estack_skills "Codex" "$CODEX_DIR/skills"

# 5. Clean JSON hooks, skills.json entries, and appended rule includes
python3 - "$STACK_DIR" "$GEMINI_CONFIG_DIR" "$CLAUDE_DIR" "$CODEX_DIR" <<'PY'
import json
import os
import sys
from pathlib import Path

stack_dir, gemini_dir, claude_dir, codex_dir = [Path(p) for p in sys.argv[1:5]]
guard_marker = "safety-guard.py"

# Antigravity skills.json
skills_json = gemini_dir / "skills.json"
if skills_json.is_file():
    data = json.loads(skills_json.read_text(encoding="utf-8"))
    entries = data.get("entries") or []
    filtered = [
        e for e in entries
        if not (isinstance(e, dict) and e.get("path") in ("~/.agent-stack/skills", str(stack_dir / "skills")))
    ]
    if len(filtered) != len(entries):
        data["entries"] = filtered
        skills_json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  [Antigravity] Removed estack entry from {skills_json}")

# Antigravity hooks.json
gemini_hooks = gemini_dir / "hooks.json"
if gemini_hooks.is_file():
    data = json.loads(gemini_hooks.read_text(encoding="utf-8"))
    removed_any = False
    for key in ("agent-stack-safety-guard", "agent-stack-verify-fast"):
        if key in data:
            del data[key]
            removed_any = True
    if removed_any:
        gemini_hooks.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  [Antigravity] Removed estack hooks from {gemini_hooks}")

# Claude settings.json & Codex hooks.json
hook_markers = ("safety-guard.py", "verify-fast.py")
for label, cfg_path in (("Claude Code", claude_dir / "settings.json"), ("Codex", codex_dir / "hooks.json")):
    if not cfg_path.is_file():
        continue
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    hooks_obj = data.get("hooks") or {}
    changed = False
    for ev_name in ("PreToolUse", "PostToolUse"):
        arr = hooks_obj.get(ev_name)
        if isinstance(arr, list):
            filtered = [
                entry for entry in arr
                if not (
                    isinstance(entry, dict)
                    and any(
                        isinstance(h, dict)
                        and any(m in str(h.get("command", "")) for m in hook_markers)
                        and str(stack_dir) in str(h.get("command", ""))
                        for h in (entry.get("hooks") or [])
                    )
                )
            ]
            if len(filtered) != len(arr):
                hooks_obj[ev_name] = filtered
                changed = True
    if changed:
        cfg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  [{label}] Removed estack hooks from {cfg_path}")

# Remove appended include lines in non-symlink rule files
for label, md_path in (
    ("Antigravity", gemini_dir / "AGENTS.md"),
    ("Claude Code", claude_dir / "CLAUDE.md"),
):
    if md_path.is_file() and not md_path.is_symlink():
        lines = md_path.read_text(encoding="utf-8").splitlines()
        kept = [l for l in lines if ".agent-stack/RULES.md" not in l and str(stack_dir / "RULES.md") not in l]
        if len(kept) != len(lines):
            content = "\n".join(kept).strip()
            if content:
                md_path.write_text(content + "\n", encoding="utf-8")
                print(f"  [{label}] Removed estack import from {md_path}")
            else:
                md_path.unlink()
                print(f"  [{label}] Removed empty {md_path}")
PY

echo ""
echo "Done! All estack links and hooks were removed cleanly."
echo "Your repository folder ($STACK_DIR) was kept intact. Delete it manually if you want full removal."
