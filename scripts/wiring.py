"""Paths and registrations used by the installer and doctor."""

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

CONFIG = {"antigravity": ".gemini/config/hooks.json",
          "claudeAgent": ".claude/settings.json", "codex": ".codex/hooks.json"}
RULES = {"antigravity": ".gemini/config/AGENTS.md",
         "claudeAgent": ".claude/CLAUDE.md", "codex": ".codex/AGENTS.md"}
MATCHERS = {"antigravity": ("run_command", "edit_file|write_file"),
            "claudeAgent": ("Bash", "Edit|Write|MultiEdit"),
            "codex": ("^(?:Bash|shell|exec_command)$", "^(?:apply_patch|edit_file|write_file)$")}
EVENTS = {
    "PreToolUse": "safety-guard",
    "PostToolUse": "verify-fast",
    "PreInvocation": "prompt-router",
    "UserPromptSubmit": "prompt-router",
}


def read_json(path):
    data = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected an object in {path}")
    return data


def command(root, script):
    path = str(root / "hooks" / (script + ".py"))
    if os.name == "nt":
        return subprocess.list2cmdline([sys.executable, path])
    return "python3 " + shlex.quote(path)


def registrations(root, provider):
    tool_events = (("PreToolUse", "safety-guard", 5), ("PostToolUse", "verify-fast", 20))
    for (event, script, timeout), matcher in zip(tool_events, MATCHERS[provider]):
        hook = {"type": "command", "command": command(root, script)}
        if provider != "claudeAgent":
            hook["timeout"] = timeout
        key = "agent-stack-" + script if provider == "antigravity" else "hooks"
        yield key, event, matcher, hook, False
    prompt_hook = {"type": "command", "command": command(root, "prompt-router")}
    if provider != "claudeAgent":
        prompt_hook["timeout"] = 5
    if provider == "antigravity":
        yield "agent-stack-prompt-router", "PreInvocation", None, prompt_hook, True
    else:
        yield "hooks", "UserPromptSubmit", None, prompt_hook, False


def managed_commands(root, script):
    path = root / "hooks" / (script + ".py")
    return {command(root, script), f"python3 {path}",
            *(f'{launcher} "{path}"' for launcher in ("py -3", "python", "python3"))}


def antigravity_config_dirs(home):
    dirs = [".gemini/config"]
    t3_root = home / ".t3/userdata/providers/antigravity"
    if t3_root.is_dir():
        for profile in sorted(t3_root.iterdir()):
            cfg = profile / "config"
            if cfg.is_dir():
                dirs.append(cfg.relative_to(home).as_posix())
    return dirs


def hook_configs(home):
    for cfg in antigravity_config_dirs(home):
        yield "antigravity", f"{cfg}/hooks.json"
    yield "claudeAgent", CONFIG["claudeAgent"]
    yield "codex", CONFIG["codex"]


def rule_targets(home):
    for cfg in antigravity_config_dirs(home):
        yield "antigravity", f"{cfg}/AGENTS.md"
    yield "claudeAgent", RULES["claudeAgent"]
    yield "codex", RULES["codex"]


def links(root, home=None):
    base_home = (home or Path.home()).resolve()
    yield ".agents/pstack-models.md", root / "pstack-models.md"
    yield ".claude/rules/pstack-models.md", root / "pstack-models.md"
    for cfg in antigravity_config_dirs(base_home):
        yield f"{cfg}/plugins/pstack", root / "upstream-pstack"
    for agent in (root / "upstream-pstack/agents").glob("*.md"):
        yield ".claude/agents/" + agent.name, agent
    for tree in ("upstream-pstack/skills", "skills"):
        for skill in (root / tree).glob("*/SKILL.md"):
            for tool in (".claude", ".codex"):
                yield f"{tool}/skills/{skill.parent.name}", skill.parent


def linked(path, target):
    return (path.is_symlink() or (os.name == "nt" and path.is_dir())) and path.resolve() == target.resolve()


def matches(path, target):
    if not path.exists() or not target.exists():
        return False
    if linked(path, target):
        return True
    return (os.name == "nt" and path.is_file() and not path.is_symlink()
            and path.read_bytes() == target.read_bytes())


def rule_body(root, provider):
    source = root / "RULES.md"
    if provider == "codex":
        return source.read_text(encoding="utf-8").rstrip()
    if provider == "claudeAgent":
        return "@" + source.as_posix()
    return f"@[agent-stack-rules]({source.as_posix()})"


ANTIGRAVITY_SKILL_TREES = (
    ("Antigravity overlay registration", "skills"),
    ("Antigravity pstack skills registration", "upstream-pstack/skills"),
)


def skill_path(root, subpath="skills"):
    return (f"~/.agent-stack/{subpath}" if root == Path.home().resolve() / ".agent-stack"
            else (root / subpath).as_posix())


def skill_variants(root, subpath="skills"):
    target = root / subpath
    return {skill_path(root, subpath), str(target), target.as_posix()}
