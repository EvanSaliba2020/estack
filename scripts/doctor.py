#!/usr/bin/env python3
"""Inspect installed resources and exercise the expected hook commands in isolation."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from roster import render_files
from wiring import (ANTIGRAVITY_SKILL_TREES, hook_configs, links, matches,
                    read_json, registrations, rule_body, rule_targets,
                    skill_variants)


def probe(provider, event, cmd, directory):
    agy = provider == "antigravity"
    if event in ("PreInvocation", "UserPromptSubmit"):
        with tempfile.TemporaryDirectory(prefix="estack-prompt-probe-") as standalone:
            empty_dir = Path(standalone)
            nested_empty = directory / "empty-child"
            nested_empty.mkdir(exist_ok=True)
            if agy:
                payloads = [
                    {"hookEventName": "PreInvocation", "invocationNum": 0,
                     "lastUserInput": "Build a new portfolio web app", "cwd": str(empty_dir)},
                    {"hookEventName": "PreInvocation", "invocationNum": 1,
                     "lastUserInput": "Build a new portfolio web app", "cwd": str(empty_dir)},
                    {"hookEventName": "PreInvocation", "invocationNum": 0,
                     "lastUserInput": "Build a new portfolio web app", "cwd": str(nested_empty)},
                ]
            else:
                payloads = [
                    {"hook_event_name": "UserPromptSubmit",
                     "prompt": "Build a new portfolio web app", "cwd": str(empty_dir)},
                    {"hook_event_name": "UserPromptSubmit",
                     "prompt": "ok", "cwd": str(empty_dir)},
                    {"hook_event_name": "UserPromptSubmit",
                     "prompt": "Build a new portfolio web app", "cwd": str(nested_empty)},
                ]
            for index, payload in enumerate(payloads):
                result = subprocess.run(cmd, shell=True, input=json.dumps(payload), cwd=empty_dir, timeout=5,
                                        capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                if result.returncode:
                    return False
                if agy:
                    response = json.loads(result.stdout)
                    steps = response.get("injectSteps") or []
                    msg = steps[0].get("systemMessage", {}).get("systemMessage", "") if steps else ""
                    if index == 0 and "new-project" not in msg:
                        return False
                    if index == 1 and response != {}:
                        return False
                    if index == 2 and "new-project" in msg:
                        return False
                elif index == 0:
                    response = json.loads(result.stdout)
                    out = response.get("hookSpecificOutput") or {}
                    if out.get("hookEventName") != "UserPromptSubmit" or "new-project" not in out.get("additionalContext", ""):
                        return False
                elif index == 1 and result.stdout.strip() != "":
                    return False
                elif index == 2 and "new-project" in result.stdout:
                    return False
        return True
    if event == "PreToolUse":
        payloads = [
            {"toolCall": {"name": "run_command", "args": {"CommandLine": value}}}
            if agy else {"tool_name": "Bash", "tool_input": {"command": value}}
            for value in ["git add .env", "git add .env.example"]
        ]
    else:
        file = directory / "probe.py"
        file.write_text("def broken(:\n", encoding="utf-8")
        if agy:
            payload = {"toolCall": {"name": "edit_file", "args": {"Path": str(file)}}}
        elif provider == "codex":
            patch = "*** Begin Patch\n*** Add File: probe.py\n+def broken(:\n*** End Patch"
            payload = {"tool_name": "apply_patch", "tool_input": {"command": patch}}
        else:
            payload = {"tool_name": "Edit", "tool_input": {"file_path": str(file)}}
        payloads = [payload]

    for index, payload in enumerate(payloads):
        payload.update(cwd=str(directory), hook_event_name=event)
        result = subprocess.run(cmd, shell=True, input=json.dumps(payload), cwd=directory, timeout=5,
                                capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        if agy:
            response = json.loads(result.stdout)
            if result.returncode:
                return False
            if event == "PreToolUse":
                if response.get("decision") != ("deny" if index == 0 else "allow"):
                    return False
            elif "probe.py" not in response.get("overwriteResult", ""):
                return False
        elif result.returncode != (2 if index == 0 else 0):
            return False
        elif event == "PostToolUse" and "probe.py" not in result.stderr:
            return False
        elif event == "PreToolUse" and index == 0 and "Blocked" not in result.stderr:
            return False
    return True


def check_install(root):
    home = Path.home().resolve()
    checks = []
    guards = []
    errors = (OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.SubprocessError)

    def check(label, ok):
        checks.append({"label": label, "ok": bool(ok)})

    try:
        expected = render_files(read_json(root / "models.json"))
        check("Model policy", True)
        for name, content in expected.items():
            path = root / name
            check(name + " matches registry", path.is_file() and path.read_text(encoding="utf-8") == content)
    except errors as exc:
        check(f"Model policy or generated roster: {exc}", False)

    upstream = len(list((root / "upstream-pstack/skills").glob("*/SKILL.md")))
    overlay = len(list((root / "skills").glob("*/SKILL.md")))
    check("Upstream pstack skills", upstream >= 50)
    check("Overlay skills", overlay >= 7)
    for name in ["hooks/safety-guard.py", "hooks/verify-fast.py", "hooks/prompt-router.py",
                 "scripts/telemetry.py", "scripts/setup-verify-hook.py", "scripts/radar-digest.py",
                 "scripts/route.py", "scripts/manage.py", "assets/status.html",
                 "scripts/render-status.py", "scripts/sync-models.py"]:
        check(name, (root / name).is_file())
    for name, src in links(root, home):
        check(name, matches(home / name, src))
    for provider, name in rule_targets(home):
        path = home / name
        try:
            text = path.read_text(encoding="utf-8-sig")
            body = rule_body(root, provider)
            check(name, matches(path, root / "RULES.md") or body in text or (provider != "codex" and
                  body.replace((root / "RULES.md").as_posix(), "~/.agent-stack/RULES.md") in text))
        except errors:
            check(name, False)
    try:
        entries = read_json(home / ".gemini/config/skills.json").get("entries", [])
    except errors:
        entries = None
    for label, sub in ANTIGRAVITY_SKILL_TREES:
        variants = skill_variants(root, sub)
        check(label, isinstance(entries, list) and any(
            isinstance(e, dict) and isinstance(e.get("path"), str)
            and e.get("path") in variants and e.get("enabled", True) is True
            for e in entries))

    with tempfile.TemporaryDirectory(prefix="estack-doctor-") as folder:
        directory = Path(folder)
        (directory / ".agents").mkdir()
        (directory / ".git").mkdir()
        command = subprocess.list2cmdline([sys.executable, "-m", "py_compile", "probe.py"]) if os.name == "nt" else "python3 -m py_compile probe.py"
        config = {"checks": [{"command": command, "extensions": [".py"]}]}
        (directory / ".agents/verify-fast.json").write_text(json.dumps(config), encoding="utf-8")
        for provider, name in hook_configs(home):
            try:
                settings = read_json(home / name)
            except errors:
                settings = {}
            label_prefix = f"{provider} ({name})" if name != ".gemini/config/hooks.json" and provider == "antigravity" else provider
            for key, event, matcher, hook, flat in registrations(root, provider):
                try:
                    container = settings.get(key, {})
                    if not isinstance(container, dict) or container.get("enabled", True) is not True:
                        registered = False
                    else:
                        groups = container.get(event, [])
                        if flat:
                            registered = isinstance(groups, list) and any(
                                isinstance(h, dict) and isinstance(h.get("command"), str)
                                and h.get("command") == hook["command"]
                                and h.get("type") == hook["type"]
                                and h.get("enabled", True) is True
                                and isinstance(h.get("timeout", hook.get("timeout", 0)), (int, float))
                                and h.get("timeout", hook.get("timeout", 0)) >= hook.get("timeout", 0)
                                for h in groups)
                        else:
                            registered = isinstance(groups, list) and any(
                                isinstance(h, dict) and isinstance(h.get("command"), str)
                                and h.get("command") == hook["command"]
                                and h.get("type") == hook["type"]
                                and h.get("enabled", True) is True
                                and isinstance(h.get("timeout", hook.get("timeout", 0)), (int, float))
                                and h.get("timeout", hook.get("timeout", 0)) >= hook.get("timeout", 0)
                                for g in groups if isinstance(g, dict) and isinstance(g.get("hooks"), list)
                                and (g.get("matcher") in (None, "") if matcher is None else g.get("matcher") == matcher)
                                and g.get("enabled", True) is True
                                for h in g["hooks"])
                    ok = registered and probe(provider, event, hook["command"], directory)
                except errors:
                    ok = False
                check(f"{label_prefix} {event} registration and isolated command", ok)
                if ok and event == "PreToolUse" and provider not in guards:
                    guards.append(provider)
    failures = [c["label"] for c in checks if not c["ok"]]
    return {"ok": not failures, "total": len(checks), "passed": len(checks) - len(failures),
            "failures": failures, "checks": checks, "guards": guards,
            "pstackSkills": upstream, "overlaySkills": overlay}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stack_dir", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = check_install(args.stack_dir.expanduser().resolve())
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for item in report["checks"]:
            if not item["ok"] or not item["label"].startswith((".claude/skills/", ".codex/skills/")):
                print("[OK  ]" if item["ok"] else "[FAIL]", item["label"])
        print(f"{report['passed']}/{report['total']} checks passed, including individual skill links")
        print("Result:", "ALL CHECKS PASSED" if report["ok"] else "ISSUES FOUND")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
