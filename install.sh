#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STACK_DIR="${AGENT_STACK_DIR:-$HOME/.agent-stack}"
AGENTS_SHARED_DIR="$HOME/.agents"
GEMINI_CONFIG_DIR="$HOME/.gemini/config"
CLAUDE_DIR="$HOME/.claude"
CODEX_DIR="$HOME/.codex"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"

echo "Installing global agent stack (verbatim pstack + T3 multi-model overlay) into: $STACK_DIR"

# 1. Sync files into ~/.agent-stack (skip copy if running in-place)
mkdir -p "$STACK_DIR/skills" "$STACK_DIR/hooks" "$STACK_DIR/scripts" "$STACK_DIR/assets"
if [[ "$SCRIPT_DIR" != "$STACK_DIR" ]]; then
  for f in .gitignore LICENSE EVOLUTION.md models.json RULES.md t3-pstack-adapter.md README.md install.sh update-pstack.sh uninstall.sh install.ps1 update-pstack.ps1 uninstall.ps1; do
    cp "$SCRIPT_DIR/$f" "$STACK_DIR/$f"
  done
  cp "$SCRIPT_DIR/hooks/safety-guard.py" "$STACK_DIR/hooks/safety-guard.py"
  cp "$SCRIPT_DIR/hooks/verify-fast.py" "$STACK_DIR/hooks/verify-fast.py"
  cp "$SCRIPT_DIR/scripts/sync-models.py" "$STACK_DIR/scripts/sync-models.py"
  cp "$SCRIPT_DIR/scripts/doctor.py" "$STACK_DIR/scripts/doctor.py"
  cp "$SCRIPT_DIR/scripts/render-status.py" "$STACK_DIR/scripts/render-status.py"
  cp "$SCRIPT_DIR/scripts/telemetry.py" "$STACK_DIR/scripts/telemetry.py"
  cp "$SCRIPT_DIR/scripts/setup-verify-hook.py" "$STACK_DIR/scripts/setup-verify-hook.py"
  cp "$SCRIPT_DIR/scripts/radar-digest.py" "$STACK_DIR/scripts/radar-digest.py"
  if [[ -d "$SCRIPT_DIR/assets" ]]; then
    cp -R "$SCRIPT_DIR/assets/." "$STACK_DIR/assets/"
  fi
  if [[ -d "$SCRIPT_DIR/.github" ]]; then
    mkdir -p "$STACK_DIR/.github"
    cp -R "$SCRIPT_DIR/.github/." "$STACK_DIR/.github/"
  fi
  chmod +x "$STACK_DIR/install.sh" "$STACK_DIR/update-pstack.sh" "$STACK_DIR/uninstall.sh" \
    "$STACK_DIR/hooks/safety-guard.py" "$STACK_DIR/hooks/verify-fast.py" \
    "$STACK_DIR/scripts/sync-models.py" "$STACK_DIR/scripts/doctor.py" \
    "$STACK_DIR/scripts/render-status.py" "$STACK_DIR/scripts/telemetry.py" \
    "$STACK_DIR/scripts/setup-verify-hook.py" "$STACK_DIR/scripts/radar-digest.py"

  # Mirror overlay skills cleanly (removing renamed/removed overlay skills)
  rm -rf "$STACK_DIR/skills"
  mkdir -p "$STACK_DIR/skills"
  for skill_dir in "$SCRIPT_DIR"/skills/*; do
    [[ -d "$skill_dir" ]] || continue
    skill_name="$(basename "$skill_dir")"
    cp -R "$skill_dir" "$STACK_DIR/skills/$skill_name"
  done

  if [[ -d "$SCRIPT_DIR/upstream-pstack" && ! -d "$STACK_DIR/upstream-pstack" ]]; then
    cp -R "$SCRIPT_DIR/upstream-pstack" "$STACK_DIR/upstream-pstack"
  fi
fi

# Generate pstack-models.md and ACTIVE-ROLES.md from models.json
python3 "$STACK_DIR/scripts/sync-models.py" "$STACK_DIR"

if [[ ! -d "$STACK_DIR/upstream-pstack/skills" ]]; then
  echo "ERROR: Missing $STACK_DIR/upstream-pstack/skills. Run $STACK_DIR/update-pstack.sh first to clone upstream pstack." >&2
  exit 1
fi

safe_symlink() {
  local src="$1"
  local dest="$2"
  local label="$3"
  mkdir -p "$(dirname "$dest")"
  if [[ -L "$dest" && "$(readlink "$dest")" == "$src" ]]; then
    return 0
  elif [[ -L "$dest" ]]; then
    rm "$dest"
  elif [[ -e "$dest" ]]; then
    mv "$dest" "${dest}.bak.${TIMESTAMP}"
    echo "  [$label] Backed up existing $dest"
  fi
  ln -s "$src" "$dest"
}

prune_stale_skill_links() {
  local label="$1"
  local dest_skills_dir="$2"
  [[ -d "$dest_skills_dir" ]] || return 0
  for link in "$dest_skills_dir"/*; do
    [[ -L "$link" ]] || continue
    local target
    target="$(readlink "$link")"
    if [[ "$target" == "$STACK_DIR/skills/"* || "$target" == "$STACK_DIR/upstream-pstack/skills/"* ]] && [[ ! -e "$link" ]]; then
      rm "$link"
      echo "  [$label] Removed stale skill symlink $(basename "$link")"
    fi
  done
}

link_skill_tree() {
  local label="$1"
  local src_root="$2"
  local dest_skills_dir="$3"
  local count=0
  mkdir -p "$dest_skills_dir"
  for skill_dir in "$src_root"/*; do
    [[ -d "$skill_dir" && -f "$skill_dir/SKILL.md" ]] || continue
    local skill_name
    skill_name="$(basename "$skill_dir")"
    safe_symlink "$skill_dir" "$dest_skills_dir/$skill_name" "$label"
    count=$((count + 1))
  done
  echo "  [$label] Linked $count skills from $src_root"
}

# 2. Shared pstack-models.md (~/.agents/pstack-models.md — read by Antigravity & Codex)
safe_symlink "$STACK_DIR/pstack-models.md" "$AGENTS_SHARED_DIR/pstack-models.md" "Shared"
echo "  [Shared] Linked $AGENTS_SHARED_DIR/pstack-models.md"

# 3. Wire Antigravity (~/.gemini/config)
mkdir -p "$GEMINI_CONFIG_DIR/plugins"

GEMINI_RULES="$GEMINI_CONFIG_DIR/AGENTS.md"
if [[ ! -e "$GEMINI_RULES" && ! -L "$GEMINI_RULES" ]]; then
  ln -s "$STACK_DIR/RULES.md" "$GEMINI_RULES"
  echo "  [Antigravity] Linked $GEMINI_RULES -> $STACK_DIR/RULES.md"
elif [[ -L "$GEMINI_RULES" && "$(readlink "$GEMINI_RULES")" == "$STACK_DIR/RULES.md" ]]; then
  echo "  [Antigravity] $GEMINI_RULES already linked."
elif grep -Fq "$STACK_DIR/RULES.md" "$GEMINI_RULES" 2>/dev/null; then
  echo "  [Antigravity] $GEMINI_RULES already references $STACK_DIR/RULES.md."
else
  cp "$GEMINI_RULES" "${GEMINI_RULES}.bak.${TIMESTAMP}"
  printf '\n@[agent-stack-rules](%s/RULES.md)\n' "$STACK_DIR" >> "$GEMINI_RULES"
  echo "  [Antigravity] Backed up and appended include to $GEMINI_RULES"
fi

# Register verbatim pstack as a global Antigravity plugin (avoids /swarm collision via /pstack:swarm)
safe_symlink "$STACK_DIR/upstream-pstack" "$GEMINI_CONFIG_DIR/plugins/pstack" "Antigravity"
echo "  [Antigravity] Linked pstack plugin at $GEMINI_CONFIG_DIR/plugins/pstack"

# Register personal overlay skills in ~/.gemini/config/skills.json
GEMINI_SKILLS_JSON="$GEMINI_CONFIG_DIR/skills.json"
python3 - "$GEMINI_SKILLS_JSON" "$STACK_DIR/skills" "$TIMESTAMP" <<'PY'
import json
import os
import shutil
import sys

config_path, skills_path, ts = sys.argv[1], sys.argv[2], sys.argv[3]
data = {}
existed = os.path.exists(config_path)
if existed:
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)

entries = data.setdefault("entries", [])
home = os.path.expanduser("~")
rel_home = "~/" + os.path.relpath(skills_path, home) if skills_path.startswith(home + os.sep) else skills_path
existing_paths = {e.get("path") for e in entries if isinstance(e, dict)}

if skills_path not in existing_paths and rel_home not in existing_paths:
    if existed:
        shutil.copy2(config_path, f"{config_path}.bak.{ts}")
    entries.append({"path": rel_home})
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"  [Antigravity] Added {rel_home} to {config_path}")
else:
    print(f"  [Antigravity] {config_path} already includes {rel_home}")
PY

# Register safety-guard (PreToolUse) and opt-in verify-fast (PostToolUse) hooks in ~/.gemini/config/hooks.json
GEMINI_HOOKS_JSON="$GEMINI_CONFIG_DIR/hooks.json"
python3 - "$GEMINI_HOOKS_JSON" "$STACK_DIR/hooks/safety-guard.py" "$STACK_DIR/hooks/verify-fast.py" "$TIMESTAMP" <<'PY'
import json
import os
import shutil
import sys

hooks_path, guard_script, verify_script, ts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
data = {}
existed = os.path.exists(hooks_path)
if existed:
    with open(hooks_path, "r", encoding="utf-8") as f:
        data = json.load(f)

desired_guard = {
    "PreToolUse": [
        {
            "matcher": "run_command",
            "hooks": [
                {
                    "type": "command",
                    "command": f"python3 {guard_script}",
                    "timeout": 5,
                }
            ],
        }
    ]
}

desired_verify = {
    "PostToolUse": [
        {
            "matcher": "edit_file|write_file",
            "hooks": [
                {
                    "type": "command",
                    "command": f"python3 {verify_script}",
                    "timeout": 20,
                }
            ],
        }
    ]
}

changed = False
if data.get("agent-stack-safety-guard") != desired_guard:
    data["agent-stack-safety-guard"] = desired_guard
    changed = True
if data.get("agent-stack-verify-fast") != desired_verify:
    data["agent-stack-verify-fast"] = desired_verify
    changed = True

if changed:
    if existed:
        shutil.copy2(hooks_path, f"{hooks_path}.bak.{ts}")
    with open(hooks_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"  [Antigravity] Wired safety-guard and verify-fast hooks in {hooks_path}")
else:
    print(f"  [Antigravity] {hooks_path} already has safety-guard and verify-fast hooks")
PY

# 4. Wire Claude Code (~/.claude)
mkdir -p "$CLAUDE_DIR/rules" "$CLAUDE_DIR/agents"

CLAUDE_RULES="$CLAUDE_DIR/CLAUDE.md"
CLAUDE_IMPORT="@$STACK_DIR/RULES.md"
if [[ ! -e "$CLAUDE_RULES" && ! -L "$CLAUDE_RULES" ]]; then
  printf '%s\n' "$CLAUDE_IMPORT" > "$CLAUDE_RULES"
  echo "  [Claude Code] Created $CLAUDE_RULES importing $STACK_DIR/RULES.md"
elif grep -Fq "$STACK_DIR/RULES.md" "$CLAUDE_RULES" 2>/dev/null || grep -Fq "~/.agent-stack/RULES.md" "$CLAUDE_RULES" 2>/dev/null; then
  echo "  [Claude Code] $CLAUDE_RULES already references $STACK_DIR/RULES.md."
else
  cp "$CLAUDE_RULES" "${CLAUDE_RULES}.bak.${TIMESTAMP}"
  printf '\n%s\n' "$CLAUDE_IMPORT" >> "$CLAUDE_RULES"
  echo "  [Claude Code] Backed up and appended import to $CLAUDE_RULES"
fi

safe_symlink "$STACK_DIR/pstack-models.md" "$CLAUDE_DIR/rules/pstack-models.md" "Claude Code"
echo "  [Claude Code] Linked $CLAUDE_DIR/rules/pstack-models.md"

prune_stale_skill_links "Claude Code" "$CLAUDE_DIR/skills"
link_skill_tree "Claude Code" "$STACK_DIR/upstream-pstack/skills" "$CLAUDE_DIR/skills"
link_skill_tree "Claude Code" "$STACK_DIR/skills" "$CLAUDE_DIR/skills"

for agent_file in "$STACK_DIR"/upstream-pstack/agents/*.md; do
  [[ -f "$agent_file" ]] || continue
  safe_symlink "$agent_file" "$CLAUDE_DIR/agents/$(basename "$agent_file")" "Claude Code"
done
echo "  [Claude Code] Linked pstack subagent definitions into $CLAUDE_DIR/agents/"

# Register safety-guard (PreToolUse) and opt-in verify-fast (PostToolUse) hooks in ~/.claude/settings.json
CLAUDE_SETTINGS_JSON="$CLAUDE_DIR/settings.json"
python3 - "$CLAUDE_SETTINGS_JSON" "$STACK_DIR/hooks/safety-guard.py" "$STACK_DIR/hooks/verify-fast.py" "$TIMESTAMP" <<'PY'
import json
import os
import shutil
import sys

settings_path, guard_script, verify_script, ts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
data = {}
existed = os.path.exists(settings_path)
if existed:
    with open(settings_path, "r", encoding="utf-8") as f:
        data = json.load(f)

hooks = data.setdefault("hooks", {})
changed = False

def ensure_hook(event_name, matcher, cmd_str):
    global changed
    arr = hooks.setdefault(event_name, [])
    already = any(
        isinstance(entry, dict)
        and any(isinstance(h, dict) and h.get("command") == cmd_str for h in (entry.get("hooks") or []))
        for entry in arr
    )
    if not already:
        arr.append({"matcher": matcher, "hooks": [{"type": "command", "command": cmd_str}]})
        changed = True

ensure_hook("PreToolUse", "Bash", f"python3 {guard_script}")
ensure_hook("PostToolUse", "Edit|Write|MultiEdit", f"python3 {verify_script}")

if changed:
    if existed:
        shutil.copy2(settings_path, f"{settings_path}.bak.{ts}")
    with open(settings_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"  [Claude Code] Wired safety-guard and verify-fast hooks in {settings_path}")
else:
    print(f"  [Claude Code] {settings_path} already has safety-guard and verify-fast hooks")
PY

# 5. Wire Codex (~/.codex)
mkdir -p "$CODEX_DIR"

CODEX_RULES="$CODEX_DIR/AGENTS.md"
if [[ ! -e "$CODEX_RULES" && ! -L "$CODEX_RULES" ]]; then
  ln -s "$STACK_DIR/RULES.md" "$CODEX_RULES"
  echo "  [Codex] Linked $CODEX_RULES -> $STACK_DIR/RULES.md"
elif [[ -L "$CODEX_RULES" && "$(readlink "$CODEX_RULES")" == "$STACK_DIR/RULES.md" ]]; then
  echo "  [Codex] $CODEX_RULES already linked."
elif grep -Fq "$STACK_DIR/RULES.md" "$CODEX_RULES" 2>/dev/null; then
  echo "  [Codex] $CODEX_RULES already references $STACK_DIR/RULES.md."
else
  cp "$CODEX_RULES" "${CODEX_RULES}.bak.${TIMESTAMP}"
  printf '\n<!-- Also see global agent-stack rules at %s/RULES.md -->\n' "$STACK_DIR" >> "$CODEX_RULES"
  cat "$STACK_DIR/RULES.md" >> "$CODEX_RULES"
  echo "  [Codex] Backed up and appended rules to $CODEX_RULES"
fi

prune_stale_skill_links "Codex" "$CODEX_DIR/skills"
link_skill_tree "Codex" "$STACK_DIR/upstream-pstack/skills" "$CODEX_DIR/skills"
link_skill_tree "Codex" "$STACK_DIR/skills" "$CODEX_DIR/skills"

# Register safety-guard (PreToolUse) and opt-in verify-fast (PostToolUse) hooks in ~/.codex/hooks.json
CODEX_HOOKS_JSON="$CODEX_DIR/hooks.json"
python3 - "$CODEX_HOOKS_JSON" "$STACK_DIR/hooks/safety-guard.py" "$STACK_DIR/hooks/verify-fast.py" "$TIMESTAMP" <<'PY'
import json
import os
import shutil
import sys

hooks_path, guard_script, verify_script, ts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
data = {}
existed = os.path.exists(hooks_path)
if existed:
    with open(hooks_path, "r", encoding="utf-8") as f:
        data = json.load(f)

hooks = data.setdefault("hooks", {})
changed = False

def ensure_hook(event_name, matcher, cmd_str, timeout):
    global changed
    arr = hooks.setdefault(event_name, [])
    already = any(
        isinstance(entry, dict)
        and any(isinstance(h, dict) and h.get("command") == cmd_str for h in (entry.get("hooks") or []))
        for entry in arr
    )
    if not already:
        arr.append({"matcher": matcher, "hooks": [{"type": "command", "command": cmd_str, "timeout": timeout}]})
        changed = True

ensure_hook("PreToolUse", "^(?:Bash|shell|exec_command)$", f"python3 {guard_script}", 5)
ensure_hook("PostToolUse", "^(?:apply_patch|edit_file|write_file)$", f"python3 {verify_script}", 20)

if changed:
    if existed:
        shutil.copy2(hooks_path, f"{hooks_path}.bak.{ts}")
    with open(hooks_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"  [Codex] Wired safety-guard and verify-fast hooks in {hooks_path}")
else:
    print(f"  [Codex] {hooks_path} already has safety-guard and verify-fast hooks")
PY

echo ""
echo "Done! Global agent stack installed at $STACK_DIR"
echo "  - Model roster SSOT: $STACK_DIR/models.json -> ACTIVE-ROLES.md + pstack-models.md"
echo "  - Verbatim pstack: $STACK_DIR/upstream-pstack"
echo "  - Wired for: Antigravity (~/.gemini/config), Claude Code (~/.claude), and Codex (~/.codex)"
echo "  - Update upstream pstack: $STACK_DIR/update-pstack.sh"
echo "  - Re-evaluate frontier models: run the 'model-refresh' skill in T3 Code"
