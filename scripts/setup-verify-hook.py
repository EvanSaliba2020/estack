#!/usr/bin/env python3
"""Auto-detect fast verification checks for a repository and write .agents/verify-fast.json.

Invoked directly or via the `repo-init` skill to opt a repository into estack's
cross-harness PostToolUse fast auto-verify hook (`hooks/verify-fast.py`).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any


def detect_checks(repo_root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    pkg_json = repo_root / "package.json"
    pkg_scripts: dict[str, Any] = {}
    if pkg_json.is_file():
        try:
            pkg_scripts = (json.loads(pkg_json.read_text(encoding="utf-8")) or {}).get("scripts") or {}
        except Exception:
            pkg_scripts = {}

    pm = "npm"
    if (repo_root / "pnpm-lock.yaml").is_file():
        pm = "pnpm"
    elif (repo_root / "bun.lock").is_file() or (repo_root / "bun.lockb").is_file():
        pm = "bun"
    elif (repo_root / "yarn.lock").is_file():
        pm = "yarn"

    if "typecheck" in pkg_scripts:
        checks.append(
            {
                "name": "typecheck",
                "extensions": [".ts", ".tsx", ".mts", ".cts"],
                "command": f"{pm} run typecheck",
            }
        )
    elif (repo_root / "tsconfig.json").is_file():
        checks.append(
            {
                "name": "tsc",
                "extensions": [".ts", ".tsx", ".mts", ".cts"],
                "command": "npx --no-install tsc --noEmit",
            }
        )

    if (repo_root / "biome.json").is_file() or (repo_root / "biome.jsonc").is_file():
        checks.append(
            {
                "name": "biome",
                "extensions": [".ts", ".tsx", ".js", ".jsx", ".json"],
                "command": "npx --no-install biome check .",
            }
        )

    has_py = (
        (repo_root / "pyproject.toml").is_file()
        or (repo_root / "requirements.txt").is_file()
        or any(repo_root.glob("*.py"))
    )
    if has_py:
        if shutil.which("ruff"):
            checks.append(
                {
                    "name": "ruff",
                    "extensions": [".py"],
                    "command": "ruff check .",
                }
            )
        else:
            py_bin = "python3" if shutil.which("python3") else "python"
            checks.append(
                {
                    "name": "py-syntax",
                    "extensions": [".py"],
                    "command": f"{py_bin} -m compileall -q .",
                }
            )

    if (repo_root / "Cargo.toml").is_file():
        checks.append(
            {
                "name": "cargo-check",
                "extensions": [".rs"],
                "command": "cargo check --quiet",
            }
        )

    if (repo_root / "go.mod").is_file():
        checks.append(
            {
                "name": "go-vet",
                "extensions": [".go"],
                "command": "go vet ./...",
            }
        )

    if (repo_root / "project.godot").is_file() and shutil.which("godot"):
        checks.append(
            {
                "name": "godot-check",
                "extensions": [".gd", ".tscn"],
                "command": "godot --headless --quit --path .",
            }
        )

    return checks


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Configure opt-in .agents/verify-fast.json for a repository.",
        epilog="timeoutSeconds is shared by all matching checks and repositories, up to 15 seconds.",
    )
    parser.add_argument("repo_dir", nargs="?", default=".", help="Path to repository root")
    parser.add_argument("--force", action="store_true", help="Overwrite existing .agents/verify-fast.json")
    parser.add_argument("--dry-run", action="store_true", help="Print detected config without writing")
    args = parser.parse_args()

    repo_root = Path(args.repo_dir).expanduser().resolve()
    if not repo_root.is_dir():
        print(f"ERROR: Directory not found: {repo_root}", file=sys.stderr)
        return 1

    checks = detect_checks(repo_root)
    config = {
        "enabled": True,
        "timeoutSeconds": 15,
        "checks": checks,
    }

    if args.dry_run:
        print(json.dumps(config, indent=2))
        return 0

    out_path = repo_root / ".agents" / "verify-fast.json"
    if out_path.exists() and not args.force:
        print(f"Already exists: {out_path} (pass --force to overwrite)")
        return 0

    if not checks and not args.force:
        print("verify-fast skipped: no checks detected; .agents/verify-fast.json not written.")
        return 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} with {len(checks)} check(s): {[c['name'] for c in checks]}")
    if not checks:
        print("verify-fast skipped: no checks detected. Add checks to the configuration to enable verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
