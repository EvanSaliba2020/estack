#!/usr/bin/env python3
"""PreToolUse safety guard shared by Antigravity, Claude Code, and Codex.

Blocks clearly catastrophic shell commands (zero token cost) while leaving
normal development commands (rm -rf dist/node_modules, feature branch pushes)
untouched.
"""

import json
import re
import sys
from typing import Optional


BLOCKED_PATTERNS = [
    (
        re.compile(
            r"(?:^|[;&|]\s*)rm\s+[^\n;|&]*-[^\s]*r[^\s]*f[^\s]*\s+(?:/(?:\*|\s|$)|~(?:/|\s|$)|\$HOME(?:/|\s|$)|\.\.(?:/|\s|$))"
            r"|(?:^|[;&|]\s*)rm\s+[^\n;|&]*-[^\s]*f[^\s]*r[^\s]*\s+(?:/(?:\*|\s|$)|~(?:/|\s|$)|\$HOME(?:/|\s|$)|\.\.(?:/|\s|$))",
            re.IGNORECASE,
        ),
        "Blocked destructive `rm -rf` targeting root, home, or parent directory.",
    ),
    (
        re.compile(
            r"(?:^|[;&|]\s*)git\s+push\b[^\n;|&]*(?:--force(?!-with-lease)|\s-f\b)[^\n;|&]*\b(?:main|master)\b"
            r"|(?:^|[;&|]\s*)git\s+push\b[^\n;|&]*\b(?:main|master)\b[^\n;|&]*(?:--force(?!-with-lease)|\s-f\b)",
            re.IGNORECASE,
        ),
        "Blocked force-push to main/master. Ask the user explicitly before force-pushing a shared branch.",
    ),
    (
        re.compile(r"\bDROP\s+(?:DATABASE|SCHEMA)\b", re.IGNORECASE),
        "Blocked destructive DROP DATABASE / DROP SCHEMA command. Ask the user before destructive DB operations.",
    ),
    (
        re.compile(r"(?:^|[;&|]\s*)(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b", re.IGNORECASE),
        "Blocked piping remote script directly into a shell. Inspect the script before running.",
    ),
    (
        re.compile(r"(?:^|[;&|]\s*)mkfs\b|(?:^|[;&|]\s*)dd\b[^\n;|&]*\bof=/dev/", re.IGNORECASE),
        "Blocked raw disk/filesystem write command.",
    ),
    (
        re.compile(
            r"(?:^|[;&|]\s*)(?:Remove-Item|ri|del|rd)\b[^\n;|&]*(?:-Recurse|-r\b)[^\n;|&]*(?:[A-Za-z]:\\(?:\*|\s|$)|~(?:/|\\|\s|$)|\$HOME(?:/|\\|\s|$)|\$env:USERPROFILE(?:/|\\|\s|$))"
            r"|(?:^|[;&|]\s*)Format-Volume\b",
            re.IGNORECASE,
        ),
        "Blocked destructive Windows recursive delete or disk format command.",
    ),
]


def check_command(cmd: str) -> Optional[str]:
    for pattern, reason in BLOCKED_PATTERNS:
        if pattern.search(cmd):
            return reason
    return None


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    # Antigravity PreToolUse payload: {"toolCall": {"name": "run_command", "args": {"CommandLine": "..."}}}
    if isinstance(payload.get("toolCall"), dict):
        tool_call = payload["toolCall"]
        args = tool_call.get("args") or {}
        cmd = args.get("CommandLine") or args.get("command") or ""
        reason = check_command(cmd) if isinstance(cmd, str) else None
        if reason:
            print(json.dumps({"decision": "deny", "reason": reason}))
        else:
            print(json.dumps({"decision": "allow"}))
        return 0

    # Claude Code & Codex PreToolUse payload:
    # {"tool_name": "Bash"|"shell"|"exec_command", "tool_input": {"command"|"cmd": "..."|[...]}}
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        raw_cmd = tool_input.get("command") or tool_input.get("cmd") or ""
        if isinstance(raw_cmd, list):
            cmd = " ".join(str(part) for part in raw_cmd)
        else:
            cmd = raw_cmd if isinstance(raw_cmd, str) else ""
        reason = check_command(cmd) if cmd else None
        if reason:
            print(reason, file=sys.stderr)
            return 2
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
