#!/usr/bin/env python3
"""PreToolUse safety & secret-leak guard shared by Antigravity, Claude Code, and Codex.

Blocks catastrophic shell commands AND accidental secret leaks (staging .env/keys,
pasting raw API tokens into commands, or committing staged secrets) at zero token cost,
while leaving normal development commands untouched.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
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

# High-confidence secret token formats (avoid false positives on normal code/hashes)
SECRET_TOKEN_PATTERNS = [
    ("Anthropic/OpenAI API key", re.compile(r"\bsk-(?:ant|proj|live|test)-[A-Za-z0-9_-]{16,}")),
    ("GitHub personal access token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Slack API token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
]

SAFE_ENV_NAMES = {
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
    ".env.schema",
}

SENSITIVE_EXACT_NAMES = {
    ".env",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
    "credentials.json",
    "secrets.json",
    ".npmrc",
    ".pypirc",
    ".netrc",
}

SENSITIVE_EXTENSIONS = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")


def is_sensitive_filename(path_str: str) -> bool:
    cleaned = path_str.strip().strip("\"'").replace("\\", "/")
    if not cleaned or cleaned.startswith("-"):
        return False
    name = cleaned.rsplit("/", 1)[-1].lower()
    if name in SAFE_ENV_NAMES:
        return False
    if name in SENSITIVE_EXACT_NAMES:
        return True
    if name.startswith(".env."):
        return True
    if name.startswith("service-account") and name.endswith(".json"):
        return True
    if any(name.endswith(ext) for ext in SENSITIVE_EXTENSIONS):
        return True
    return False


def find_secret_token(text: str) -> Optional[str]:
    for label, pattern in SECRET_TOKEN_PATTERNS:
        if pattern.search(text):
            return label
    return None


def check_git_add(cmd: str) -> Optional[str]:
    # Split compound shell commands so we inspect every `git add ...` segment
    for segment in re.split(r"(?:&&|\|\||;|\n)", cmd):
        seg = segment.strip()
        if not re.search(r"\bgit\b(?:\s+-C\s+\S+)?\s+add\b", seg):
            continue
        try:
            tokens = shlex.split(seg)
        except ValueError:
            tokens = seg.split()
        try:
            add_idx = tokens.index("add")
        except ValueError:
            continue
        for tok in tokens[add_idx + 1 :]:
            if tok == "--":
                continue
            if is_sensitive_filename(tok):
                return (
                    f"Blocked staging sensitive file `{tok}` via `git add`. "
                    "Add it to `.gitignore` or commit a sanitized `.env.example` instead."
                )
    return None


def resolve_git_cwd(cmd: str, default_cwd: str) -> str:
    m = re.search(r"\bgit\s+-C\s+(\"[^\"]+\"|'[^']+'|\S+)", cmd)
    if m:
        raw = m.group(1).strip("\"'")
        p = Path(raw).expanduser()
        if p.is_dir():
            return str(p)
    return default_cwd


def check_git_commit_staged(cmd: str, default_cwd: str) -> Optional[str]:
    if not re.search(r"\bgit\b(?:\s+-C\s+\S+)?\s+commit\b", cmd):
        return None
    if re.search(r"--(?:help|dry-run)\b", cmd):
        return None

    cwd = resolve_git_cwd(cmd, default_cwd)
    try:
        names_proc = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except Exception:
        return None

    if names_proc.returncode != 0:
        return None

    staged_files = [line.strip() for line in names_proc.stdout.splitlines() if line.strip()]
    for fpath in staged_files:
        if is_sensitive_filename(fpath):
            return (
                f"Blocked `git commit`: sensitive file `{fpath}` is staged. "
                "Unstage it with `git reset HEAD <file>` and add it to `.gitignore`."
            )

    # Scan added diff lines for high-confidence secret tokens (skip self-file)
    try:
        diff_proc = subprocess.run(
            ["git", "diff", "--cached", "-U0", "--", ".", ":!hooks/safety-guard.py"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except Exception:
        return None

    if diff_proc.returncode == 0:
        current_file = ""
        for line in diff_proc.stdout.splitlines():
            if line.startswith("+++ b/"):
                current_file = line[6:]
                continue
            if not line.startswith("+") or line.startswith("+++"):
                continue
            if "safety-guard:ignore" in line:
                continue
            secret_label = find_secret_token(line[1:])
            if secret_label:
                where = f" in `{current_file}`" if current_file else ""
                return (
                    f"Blocked `git commit`: detected {secret_label}{where}. "
                    "Remove the secret or move it to an ignored environment file before committing."
                )

    return None


def check_command(cmd: str, cwd: str = "") -> Optional[str]:
    for pattern, reason in BLOCKED_PATTERNS:
        if pattern.search(cmd):
            return reason

    if "safety-guard:ignore" not in cmd:
        secret_label = find_secret_token(cmd)
        if secret_label:
            return (
                f"Blocked command containing raw {secret_label}. "
                "Pass secrets via environment variables or T3 Code `request_secret` instead of shell literals."
            )

    add_reason = check_git_add(cmd)
    if add_reason:
        return add_reason

    commit_reason = check_git_commit_staged(cmd, cwd or os.getcwd())
    if commit_reason:
        return commit_reason

    return None


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else os.getcwd()

    # Antigravity PreToolUse payload: {"toolCall": {"name": "run_command", "args": {"CommandLine": "..."}}}
    if isinstance(payload.get("toolCall"), dict):
        tool_call = payload["toolCall"]
        args = tool_call.get("args") or {}
        cmd = args.get("CommandLine") or args.get("command") or ""
        reason = check_command(cmd, cwd) if isinstance(cmd, str) else None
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
        reason = check_command(cmd, cwd) if cmd else None
        if reason:
            print(reason, file=sys.stderr)
            return 2
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
