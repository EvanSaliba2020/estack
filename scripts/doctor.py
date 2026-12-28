#!/usr/bin/env python3
"""Health check for estack across Antigravity, Claude Code, and Codex."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def check(ok: bool, label: str, detail: str = "") -> bool:
    status = "OK" if ok else "FAIL"
    suffix = f" ({detail})" if detail else ""
    print(f"[{status:4}] {label}{suffix}")
    return ok


def main() -> int:
    stack_dir = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    home = Path.home()
    all_ok = True

    print(f"estack doctor: {stack_dir}\n")

    # 1. Core files & models.json validation
    models_json = stack_dir / "models.json"
    all_ok &= check(models_json.is_file(), "models.json exists")
    if models_json.is_file():
        cfg = json.loads(models_json.read_text(encoding="utf-8"))
        roles = cfg.get("roles") or {}
        req = ["orchestrator", "backend_systems", "systems_wingman", "ui_visual", "review_audit"]
        missing = [r for r in req if r not in roles]
        all_ok &= check(not missing, "All 5 capability roles defined", ", ".join(missing) if missing else f"evaluated {cfg.get('lastEvaluated', '?')}")
        if not missing:
            bv = roles["backend_systems"]["primary"].get("vendor")
            rv = roles["review_audit"]["primary"].get("vendor")
            all_ok &= check(bv != rv, "Cross-vendor review invariant", f"backend={bv}, review={rv}")

    # 2. Generated files & upstream pstack
    all_ok &= check((stack_dir / "ACTIVE-ROLES.md").is_file(), "ACTIVE-ROLES.md generated")
    all_ok &= check((stack_dir / "pstack-models.md").is_file(), "pstack-models.md generated")
    upstream_skills = stack_dir / "upstream-pstack" / "skills"
    pstack_count = len([p for p in upstream_skills.glob("*/SKILL.md")]) if upstream_skills.is_dir() else 0
    all_ok &= check(pstack_count >= 50, "Upstream pstack skills present", f"{pstack_count} skills")

    overlay_skills = stack_dir / "skills"
    overlay_count = len([p for p in overlay_skills.glob("*/SKILL.md")]) if overlay_skills.is_dir() else 0
    all_ok &= check(overlay_count >= 5, "estack overlay skills present", f"{overlay_count} skills")

    # 3. Harness wiring
    all_ok &= check((home / ".agents" / "pstack-models.md").exists(), "Shared ~/.agents/pstack-models.md")
    all_ok &= check((home / ".gemini" / "config" / "AGENTS.md").exists(), "Antigravity AGENTS.md")
    all_ok &= check((home / ".gemini" / "config" / "plugins" / "pstack").exists(), "Antigravity pstack plugin")
    all_ok &= check((home / ".gemini" / "config" / "hooks.json").is_file(), "Antigravity safety hook config")
    all_ok &= check((home / ".claude" / "CLAUDE.md").is_file(), "Claude Code CLAUDE.md")
    all_ok &= check((home / ".claude" / "rules" / "pstack-models.md").exists(), "Claude Code pstack-models.md")
    all_ok &= check((home / ".claude" / "settings.json").is_file(), "Claude Code safety hook config")
    all_ok &= check((home / ".codex" / "AGENTS.md").exists(), "Codex AGENTS.md")
    all_ok &= check((home / ".codex" / "hooks.json").is_file(), "Codex safety hook config")

    # 4. Live safety-guard & tooling dry run
    guard = stack_dir / "hooks" / "safety-guard.py"
    if guard.is_file():
        p1 = subprocess.run(
            [sys.executable, str(guard)],
            input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf /"}}}),
            text=True,
            capture_output=True,
        )
        p2 = subprocess.run(
            [sys.executable, str(guard)],
            input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "git add .env"}}),
            text=True,
            capture_output=True,
        )
        p3 = subprocess.run(
            [sys.executable, str(guard)],
            input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "git add .env.example"}}),
            text=True,
            capture_output=True,
        )
        blocked_ok = p1.returncode == 0 and '"deny"' in p1.stdout and p2.returncode == 2
        allowed_ok = p3.returncode == 0
        all_ok &= check(blocked_ok and allowed_ok, "safety-guard.py blocks dangerous commands & secret staging")
    else:
        all_ok &= check(False, "hooks/safety-guard.py exists")

    all_ok &= check((stack_dir / "hooks" / "verify-fast.py").is_file(), "hooks/verify-fast.py (opt-in PostToolUse) installed")
    all_ok &= check((stack_dir / "scripts" / "telemetry.py").is_file(), "scripts/telemetry.py (model scorecard) installed")
    all_ok &= check((stack_dir / "scripts" / "setup-verify-hook.py").is_file(), "scripts/setup-verify-hook.py installed")
    all_ok &= check((stack_dir / "scripts" / "radar-digest.py").is_file(), "scripts/radar-digest.py installed")

    # 5. Installed CLIs (informational)
    print("\nDetected CLIs (informational):")
    for cli in ("git", "claude", "agy", "codex", "gh"):
        path = shutil.which(cli)
        print(f"  - {cli:8}: {path if path else 'not found in PATH'}")

    print("\nResult:", "ALL CHECKS PASSED" if all_ok else "ISSUES FOUND")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
