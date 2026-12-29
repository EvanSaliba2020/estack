#!/usr/bin/env python3
"""Zero-token prompt-to-workflow auto-router for Antigravity, Claude Code, and Codex.

Fires once per user turn:
- Antigravity: PreInvocation (strict integer invocationNum == 0)
- Claude Code & Codex: UserPromptSubmit

Inspects workspace state and prompt intent, injecting a concise routing hint
when a prompt maps to a structured estack/pstack workflow, and staying silent
on simple questions, casual follow-ups, solo/negated requests, or explicit skill calls.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any, Optional

STACK_ROOT = Path(__file__).resolve().parents[1]
MAX_SCAN_CHARS = 4000

IGNORED_ENTRIES = {
    ".git",
    ".DS_Store",
    ".agents",
    ".agent",
    ".claude",
    ".codex",
    ".gemini",
    ".vscode",
    ".idea",
    "Thumbs.db",
}

EXPLICIT_SKILL_NAMES = (
    "new-project",
    "repo-init",
    "estack-status",
    "model-refresh",
    "stack-radar",
    "deep-audit",
    "poteto-mode",
    "interrogate",
    "arena",
    "ui-ux",
    "tdd",
)

TRIVIAL_PROMPTS = {
    "ok",
    "okay",
    "yes",
    "yeah",
    "yep",
    "no",
    "nah",
    "thanks",
    "thank you",
    "continue",
    "go ahead",
    "sounds good",
    "do it",
    "push it",
    "lgtm",
}

# Linear non-backtracking verb + target patterns for greenfield detection
BUILD_VERB_RE = re.compile(
    r"\b(?:build|create|scaffold|make|design|start|init(?:ialize)?|generate|spin\s+up)\b",
    re.IGNORECASE,
)
BUILD_TARGET_RE = re.compile(
    r"\b(?:app|website|web\s*app|site|portfolio|game|api|service|project|tool|dashboard|platform|cli|extension|landing\s*page)\b",
    re.IGNORECASE,
)
REPO_INIT_RE = re.compile(
    r"\b(?:onboard|bootstrap|set\s*up|initialize)\s+(?:this|the)\s+(?:repo|repository|project|codebase)\b"
    r"|\b(?:create|write|add|generate)\s+(?:an?\s+)?AGENTS\.md\b",
    re.IGNORECASE,
)
RESUME_RE = re.compile(
    r"\b(?:pick\s+up\s+where|where\s+(?:did\s+we|were\s+we)\s+leave\s+off|continue\s+from\s+(?:the\s+)?(?:handoff|checkpoint)|load\s+handoff)\b"
    r"|\bresume\s+(?:this|the|our|my|from)?\s*(?:session|work|task|project|handoff|checkpoint|where)\b",
    re.IGNORECASE,
)
ESTACK_STATUS_RE = re.compile(
    r"\b(?:estack\s+status|stack\s+status|provider\s+health|show\s+(?:the\s+)?(?:stack|active\s+roles|failover\s+simulator|scorecard))\b",
    re.IGNORECASE,
)
MODEL_REFRESH_RE = re.compile(
    r"\b(?:should\s+we\s+switch\s+models|refresh\s+(?:the\s+)?models|audit\s+(?:the\s+)?model\s+roster|benchmark\s+new\s+models|update\s+models\.json)\b",
    re.IGNORECASE,
)
STACK_RADAR_RE = re.compile(
    r"\b(?:check\s+upstream\s+pstack|check\s+(?:for\s+)?(?:stack|workflow)\s+(?:updates|trends)|prune\s+old\s+rules|run\s+radar)\b",
    re.IGNORECASE,
)
ARENA_RE = re.compile(
    r"\b(?:compare\s+(?:\d+|two|three|multiple|several)\s+(?:approaches|implementations|options|designs)|side[\s-]by[\s-]side\s+(?:comparison|bake[\s-]off|implementations)|try\s+(?:multiple|three|\d+)\s+(?:ways|approaches))\b",
    re.IGNORECASE,
)
DEEP_AUDIT_RE = re.compile(
    r"\b(?:deep\s+audit|audit\s+(?:this|the)\s+(?:codebase|repo|repository|stack|app|subsystem)|(?:security|performance|accessibility|architecture)\s+audit|grill\s+(?:this|it|the\s+stack))\b",
    re.IGNORECASE,
)
REVIEW_RE = re.compile(
    r"\b(?:review\s+(?:this|the|my)\s+(?:diff|pr|pull\s+request|changes|code|branch)|check\s+(?:this|my\s+changes|everything)\s+before\s+(?:push|pushing|commit|committing|merge|merging)|hunt\s+for\s+bugs|adversarial\s+review|find\s+bugs\s+in\s+(?:this|my)\s+(?:diff|changes))\b",
    re.IGNORECASE,
)
UI_UX_RE = re.compile(
    r"\b(?:redesign|polish|improve|fix|refine)\s+(?:the\s+)?(?:ui|ux|layout|styling|design|frontend|mobile\s+layout|responsive\s+layout|hud|menus?|accessibility|css|theme)\b"
    r"|\b(?:make\s+(?:the\s+)?(?:ui|site|page|app)\s+look\s+(?:better|cleaner|more\s+polished))\b",
    re.IGNORECASE,
)
SUBSTANTIAL_WORK_RE = re.compile(
    r"\b(?:implement|build|add\s+(?:a\s+)?(?:new\s+)?feature|refactor|migrate|rewrite|architect|overhaul|fix\s+(?:this|the)\s+(?:bug|crash|race|regression|issue))\b",
    re.IGNORECASE,
)
PURE_QUESTION_RE = re.compile(
    r"^\s*(?:what|why|how|when|where|who|which|is|are|does|do|did|explain|walk\s+me\s+through|tell\s+me)\b",
    re.IGNORECASE,
)
SOLO_REQUEST_RE = re.compile(
    r"\b(?:work\s+solo|do\s+it\s+(?:yourself|alone|solo)|no\s+delegat(?:ion|es|ing)|without\s+delegat(?:ion|es|ing)|don['’]?t\s+delegate|do\s+not\s+delegate)\b",
    re.IGNORECASE,
)
NEGATED_ACTION_RE = re.compile(
    r"\b(?:do\s+not|don['’]?t|never|skip|avoid|stop|hold\s+off\s+on)\s+(?:review|audit|build|create|scaffold|refactor|implement|resume|compare|polish)\b",
    re.IGNORECASE,
)
TRIVIAL_SCOPE_RE = re.compile(
    r"\b(?:one[\s-]line|single[\s-]line|tiny|trivial|quick|minor|small)\s+(?:fix|tweak|change|edit|refactor|update)\b",
    re.IGNORECASE,
)
PRAISE_PREFIX_RE = re.compile(
    r"^\s*(?:thanks|thank\s+you|awesome|great|nice|cool|perfect|looks\s+good)\b",
    re.IGNORECASE,
)
DOLLAR_SKILL_RE = re.compile(r"(?:^|\s)\$[a-z][a-z0-9_-]*\b", re.IGNORECASE)


def display_prefix() -> str:
    try:
        if STACK_ROOT == Path.home().resolve() / ".agent-stack":
            return "~/.agent-stack"
    except OSError:
        pass
    return STACK_ROOT.as_posix()


def script_cmd(rel_path: str) -> str:
    target = STACK_ROOT / rel_path
    try:
        if STACK_ROOT == Path.home().resolve() / ".agent-stack":
            return f"python3 ~/.agent-stack/{rel_path}"
    except OSError:
        pass
    py = "python" if os.name == "nt" else "python3"
    return f"{py} {shlex.quote(target.as_posix())}"


def skill_ref(rel_path: str) -> str:
    return f"{display_prefix()}/{rel_path}"


def safe_is_dir(path: Optional[Path]) -> bool:
    if path is None:
        return False
    try:
        return path.is_dir()
    except OSError:
        return False


def find_repo_root(start: Path) -> tuple[Optional[Path], bool]:
    """Return (repo_root_or_resolved_start, is_git_repo) safely."""
    try:
        cur = start.resolve()
        for candidate in (cur, *cur.parents):
            if (candidate / ".git").exists():
                return candidate, True
        return cur, False
    except OSError:
        return None, False


def is_empty_project(directory: Path) -> bool:
    try:
        if not directory.is_dir():
            return False
        for entry in directory.iterdir():
            if entry.name not in IGNORED_ENTRIES:
                return False
        return True
    except OSError:
        return False


def has_build_new_intent(scan: str) -> bool:
    match = BUILD_VERB_RE.search(scan)
    return bool(match and BUILD_TARGET_RE.search(scan, match.end()))


def unwrap_user_prompt(raw: str) -> str:
    """Extract the real user message from T3 Code's <user_request> wrapper when present."""
    matches = re.findall(r"<user_request>\s*(.*?)\s*</user_request>", raw, re.DOTALL)
    if matches:
        inner = matches[-1]
        if "\nUser message:\n" in inner:
            inner = inner.rsplit("\nUser message:\n", 1)[-1]
        return inner.strip()
    return raw.strip()


def route_prompt(prompt: str, cwd: Optional[Path]) -> Optional[str]:
    text = unwrap_user_prompt(prompt)
    if not text or len(text) < 10:
        return None
    # Never re-route delegated T3 child tasks; they already have a scoped brief
    if text.startswith("[T3 Code: the agent in T3 thread "):
        return None
    scan = text[:MAX_SCAN_CHARS]
    lower = scan.lower()
    if lower in TRIVIAL_PROMPTS:
        return None
    # Skip explicit /slash commands, $skill mentions, named skills, solo requests, negations, and pure questions
    if scan.startswith(("/", "$")) or DOLLAR_SKILL_RE.search(scan):
        return None
    if any(re.search(rf"(?<![a-z0-9_-]){re.escape(name)}(?![a-z0-9_-])", lower) for name in EXPLICIT_SKILL_NAMES):
        return None
    if SOLO_REQUEST_RE.search(scan) or NEGATED_ACTION_RE.search(scan):
        return None
    if scan.endswith("?") and PURE_QUESTION_RE.search(scan):
        return None
    if PRAISE_PREFIX_RE.search(scan) and len(scan) < 80:
        return None

    cwd_valid = safe_is_dir(cwd)
    repo_root, is_git_repo = find_repo_root(cwd) if cwd_valid and cwd is not None else (None, False)
    # Only treat as empty greenfield project when outside a populated git repo
    if cwd_valid and repo_root is not None:
        empty_dir = is_empty_project(repo_root) if is_git_repo else is_empty_project(cwd)
    else:
        empty_dir = False

    try:
        has_handoff = bool(repo_root and (repo_root / ".agents" / "handoff.md").is_file())
        has_agents_md = bool(repo_root and (repo_root / "AGENTS.md").is_file())
    except OSError:
        has_handoff = False
        has_agents_md = False

    route_cmd = script_cmd("scripts/route.py")
    setup_cmd = script_cmd("scripts/setup-verify-hook.py")
    adapter_ref = skill_ref("t3-pstack-adapter.md")

    # 1. Explicit resume with a live checkpoint on disk
    if has_handoff and RESUME_RE.search(scan):
        return (
            "[estack auto-route] Active checkpoint detected at `.agents/handoff.md`. "
            "Read it, verify against `git status` and `git diff`, and resume from the next phase."
        )

    # 2. Empty project directory + request to build/create a new app/site/game
    if empty_dir and has_build_new_intent(scan):
        return (
            f"[estack auto-route] Empty project folder detected. Follow `{skill_ref('skills/new-project/SKILL.md')}`: "
            f"lock the stack, default compatible web apps to Vercel with `@vercel/analytics`, fan out Phase 1 scaffold "
            f"and UI tracks via `{route_cmd} <role> --providers <ids>` + `delegate_task` (per `{adapter_ref}`; do not "
            f"write multi-file scaffolds directly in the main thread, even for same-model roles), scaffold strict "
            f"tooling + `AGENTS.md` + `{setup_cmd} .`, run a delegated `ui-ux` pass, and wire T3 project scripts."
        )

    # 3. Repo onboarding
    if REPO_INIT_RE.search(scan):
        return (
            f"[estack auto-route] Repo bootstrap requested. Follow `{skill_ref('skills/repo-init/SKILL.md')}` "
            f"to write `AGENTS.md`, evaluate Vercel + `@vercel/analytics`, wire T3 project scripts, and run "
            f"`{setup_cmd} .`."
        )

    # 4. Stack maintenance skills
    if ESTACK_STATUS_RE.search(scan):
        return f"[estack auto-route] Follow `{skill_ref('skills/estack-status/SKILL.md')}` to render the live dashboard."
    if MODEL_REFRESH_RE.search(scan):
        return f"[estack auto-route] Follow `{skill_ref('skills/model-refresh/SKILL.md')}` to evaluate models and update `models.json`."
    if STACK_RADAR_RE.search(scan):
        return f"[estack auto-route] Follow `{skill_ref('skills/stack-radar/SKILL.md')}` to audit upstream `pstack` and workflow trends."

    # 5. Multi-approach comparison
    if ARENA_RE.search(scan):
        return (
            f"[estack auto-route] Multi-approach comparison requested. Follow "
            f"`{skill_ref('upstream-pstack/skills/arena/SKILL.md')}` using `{route_cmd} <role> --providers <ids>` "
            f"and T3 worktrees (per `{adapter_ref}`)."
        )

    # 6. Deep audit vs. diff review
    if DEEP_AUDIT_RE.search(scan):
        return (
            f"[estack auto-route] Audit requested. Follow `{skill_ref('skills/deep-audit/SKILL.md')}` and select "
            f"an independent reviewer via `{route_cmd} review_audit --providers <ids> --author <provider/model>`."
        )
    if REVIEW_RE.search(scan):
        return (
            f"[estack auto-route] Code review requested. Follow `{skill_ref('upstream-pstack/skills/interrogate/SKILL.md')}` "
            f"and select an independent reviewer via `{route_cmd} review_audit --providers <ids> --author <provider/model>`."
        )

    # 7. UI/UX focused work
    if UI_UX_RE.search(scan):
        return (
            f"[estack auto-route] UI/UX work detected. Follow `{skill_ref('skills/ui-ux/SKILL.md')}` "
            f"and delegate UI implementation to a fresh, scoped worker via `{route_cmd} ui_visual --providers <ids>` "
            f"+ `delegate_task` (even when `ui_visual` matches the main thread's model)."
        )

    # 8. Substantial non-trivial engineering work in an existing non-empty workspace
    if cwd_valid and not empty_dir and not TRIVIAL_SCOPE_RE.search(scan) and SUBSTANTIAL_WORK_RE.search(scan) and len(scan) >= 28:
        extra = " (No `AGENTS.md` found yet; inspect repo tooling first.)" if is_git_repo and not has_agents_md else ""
        return (
            f"[estack auto-route] Non-trivial engineering task detected. Follow "
            f"`{skill_ref('upstream-pstack/skills/poteto-mode/SKILL.md')}`: fan out scoped workers with "
            f"`{route_cmd} <role> --providers <ids>` + `delegate_task` (per `{adapter_ref}`; do not code multi-file "
            f"builds directly in the main thread, even for same-model roles), verify with real repo checks, "
            f"and update `.agents/handoff.md`."
            + extra
        )

    return None


def handle_payload(payload: dict[str, Any]) -> tuple[Optional[str], bool]:
    """Return (stdout_text_or_None, is_antigravity)."""
    agy_event = payload.get("hookEventName")
    cli_event = payload.get("hook_event_name")

    is_antigravity = (
        isinstance(agy_event, str)
        or "invocationNum" in payload
        or "lastUserInput" in payload
    )

    raw_cwd = payload.get("cwd")
    cwd = Path(raw_cwd) if isinstance(raw_cwd, str) and raw_cwd.strip() and "\x00" not in raw_cwd else None

    if is_antigravity:
        if agy_event != "PreInvocation":
            return "{}", True
        # Proto3 protojson omits default int32 0, so absent invocationNum means 0;
        # when present, require exact integer 0 (reject False, 0.0, "0", None, >=1).
        if "invocationNum" in payload:
            inv = payload["invocationNum"]
            if type(inv) is not int or inv != 0:
                return "{}", True
        prompt = payload.get("lastUserInput")
        hint = route_prompt(prompt, cwd) if isinstance(prompt, str) else None
        if not hint:
            return "{}", True
        return json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": hint}}]}), True

    # Claude Code & Codex UserPromptSubmit contract
    if isinstance(cli_event, str) and cli_event != "UserPromptSubmit":
        return None, False
    prompt = payload.get("prompt")
    hint = route_prompt(prompt, cwd) if isinstance(prompt, str) else None
    if not hint:
        return None, False
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": hint,
            }
        }
    ), False


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("--prompt", "-h", "--help"):
        parser = argparse.ArgumentParser(description="Inspect how estack auto-routes a prompt.")
        parser.add_argument("--prompt", required=True, help="Sample user prompt")
        parser.add_argument("--cwd", default=".", help="Working directory to inspect")
        args = parser.parse_args()
        hint = route_prompt(args.prompt, Path(args.cwd))
        print(hint or "(no auto-route hint)")
        return 0

    try:
        raw_bytes = sys.stdin.buffer.read()
        raw = raw_bytes.decode("utf-8").strip()
    except (UnicodeDecodeError, OSError):
        return 0
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0

    out, _ = handle_payload(payload)
    if out is not None:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
