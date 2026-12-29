import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SRC = Path(__file__).resolve().parents[1]


class Installation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "test account"
        self.stack = self.home / ".agent-stack"
        self.config = self.home / ".codex/hooks.json"
        self.rules = self.home / ".codex/AGENTS.md"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        AGENT_STACK_DIR=str(self.stack), PYTHONDONTWRITEBYTECODE="1",
                        ESTACK_TELEMETRY_FILE=str(self.home / "events.jsonl"))
        self.config.parent.mkdir(parents=True)

    def invoke(self, *cmd, ok=True, **options):
        result = subprocess.run(cmd, cwd=self.home, env=self.env, text=True,
                                capture_output=True, timeout=90, **options)
        if ok:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def manage(self, action, source=None):
        base = source or self.stack
        if os.name == "nt":
            self.invoke("pwsh", "-NoProfile", "-File", base / (action + ".ps1"))
        else:
            self.invoke("bash", base / (action + ".sh"))

    def script(self, name, *args, **kwargs):
        return self.invoke(sys.executable, self.stack / "scripts" / (name + ".py"), *args, **kwargs)

    def test_round_trip(self):
        before = b"Personal instructions\r\n"
        self.rules.write_bytes(before)
        personal = {"type": "command", "command": "python personal/verify-fast.py"}
        self.config.write_text(json.dumps({"hooks": {"PostToolUse": [
            {"matcher": "Write", "hooks": [personal]}]}}))
        link = self.home / ".codex/skills/estack-status"
        link.parent.mkdir()
        target = self.home / "original"
        target.mkdir()
        if os.name != "nt":
            link.symlink_to(target, target_is_directory=True)
        else:
            link.mkdir()
            (link / "custom").write_text("personal")
        self.manage("install", SRC)
        initial = [p.read_bytes() for p in (self.config, self.rules)]
        self.manage("install")
        self.assertEqual(initial, [p.read_bytes() for p in (self.config, self.rules)])
        self.script("doctor")
        with self.rules.open("ab") as f:
            f.write(b"After install\n")
        with (self.stack / "RULES.md").open("a") as f:
            f.write("\nSecond revision\n")
        self.manage("install")
        self.assertEqual(self.rules.read_text().count("Second revision"), 1)
        data = json.loads(self.config.read_text())
        group = next(g for g in data["hooks"]["PostToolUse"] if ".agent-stack" in str(g))
        group["hooks"].append({"type": "command", "command": "echo keep"})
        data["user"] = True
        self.config.write_text(json.dumps(data))
        self.manage("uninstall")
        self.manage("uninstall")
        self.assertEqual(self.rules.read_bytes(), before + b"After install\n")
        saved = json.loads(self.config.read_text())
        self.assertTrue(saved["user"])
        remaining = [h["command"] for g in saved["hooks"]["PostToolUse"] for h in g["hooks"]]
        self.assertCountEqual(remaining, [personal["command"], "echo keep"])
        if os.name != "nt":
            self.assertEqual(link.resolve(), target)
        else:
            self.assertEqual((link / "custom").read_text(), "personal")
        self.assertFalse(os.path.lexists(self.home / ".agents/pstack-models.md"))

    def test_doctor_and_consumers(self):
        self.manage("install", SRC)
        self.script("doctor")
        if os.name != "nt":
            command = json.loads(self.config.read_text())["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
            self.invoke("/bin/sh", "-c", command, input="{}")
        saved = self.config.read_bytes()
        self.config.write_text("{}")
        self.assertNotEqual(self.script("doctor", ok=False).returncode, 0)
        doctor = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertFalse(doctor["ok"])
        self.assertLess(doctor["passed"], doctor["total"])
        self.env["PYTHONIOENCODING"] = "cp1252"
        report = self.script("render-status", encoding="utf-8").stdout
        del self.env["PYTHONIOENCODING"]
        self.assertIn("→", report)
        page = json.loads(report.split("const DATA = ", 1)[1].split(";\n", 1)[0])
        self.assertEqual(page["doctor"], doctor)
        self.assertFalse(any(item.get("live") for item in page["providers"]))
        digest = json.loads(self.script("radar-digest", "--skip-fetch", "--json").stdout)
        self.assertEqual(digest["doctor"], doctor)
        self.config.write_bytes(saved)
        template = self.stack / "assets/status.html"
        content = template.read_bytes()
        template.unlink()
        missing = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertIn("assets/status.html", missing["failures"])
        template.write_bytes(content)
        (self.stack / "ACTIVE-ROLES.md").write_text("stale")
        self.assertNotEqual(self.script("doctor", ok=False).returncode, 0)
        self.manage("uninstall")

    def test_observed_health_and_ledger_parity(self):
        self.manage("install", SRC)
        self.script("telemetry", "record", "task_complete", "--model", "codex/gpt-6.3-astra",
                    "--outcome", "pass", "--verification", "pass", "--task-id", "T", "--attempt-id", "1")
        summary = json.loads(self.script("telemetry", "summary", "--json").stdout)
        self.assertEqual(summary["coverage"]["passes"], 1)
        self.assertTrue((self.home / "events.jsonl").exists())
        self.assertFalse((self.stack / "telemetry.jsonl").exists())
        providers = [{"id": "codex", "live": True, "models": ["gpt-6.3-astra"]},
                     {"id": "claudeAgent", "live": True, "capped": True},
                     {"id": "antigravity", "live": True}]
        html = self.script("render-status", "--providers", json.dumps(providers), "--exclude", "antigravity",
                           encoding="utf-8").stdout
        data = json.loads(html.split("const DATA = ", 1)[1].split(";\n", 1)[0])
        self.assertEqual(data["telemetry"], summary)
        self.assertEqual(set(data["routes"]), {"", "codex"})
        self.assertEqual(data["routes"]["codex"]["ui_visual"]["status"], "ready")
        self.assertEqual(data["routes"]["codex"]["review_audit"]["codex/gpt-6.3-astra"]["status"], "unavailable")
        self.assertEqual({p["state"] for p in data["providers"]}, {"enabled", "quota reported", "excluded"})
        digest = json.loads(self.script("radar-digest", "--skip-fetch", "--json").stdout)
        self.assertEqual(digest["telemetry"], summary)
        self.assertEqual(digest["doctor"], data["doctor"])
        self.manage("uninstall")

    def test_reinstall_preserves_hook_and_overlay_options(self):
        self.manage("install", SRC)
        settings = self.home / ".claude/settings.json"
        agy_hooks = self.home / ".gemini/config/hooks.json"
        overlay = self.home / ".gemini/config/skills.json"
        data = json.loads(settings.read_text())
        self.assertIn("UserPromptSubmit", data["hooks"])
        self.assertNotIn("matcher", data["hooks"]["UserPromptSubmit"][0])
        agy_data = json.loads(agy_hooks.read_text())
        self.assertIsInstance(agy_data["agent-stack-prompt-router"]["PreInvocation"][0]["command"], str)
        data["hooks"]["PostToolUse"][0]["hooks"][0]["timeout"] = 90
        data["hooks"]["UserPromptSubmit"][0]["hooks"].append({"type": "command", "command": "echo keep-prompt"})
        settings.write_text(json.dumps(data))
        agy_data["agent-stack-prompt-router"]["PreInvocation"][0]["timeout"] = 12
        agy_data["agent-stack-prompt-router"]["PreInvocation"].append({"type": "command", "command": "echo keep-agy"})
        agy_hooks.write_text(json.dumps(agy_data))
        skills = json.loads(overlay.read_text())
        self.assertEqual([e["path"] for e in skills["entries"]],
                         ["~/.agent-stack/skills", "~/.agent-stack/upstream-pstack/skills"])
        skills["entries"][0]["enabled"] = False
        overlay.write_text(json.dumps(skills))
        self.manage("install")
        self.assertEqual(json.loads(settings.read_text()), data)
        self.assertEqual(json.loads(agy_hooks.read_text()), agy_data)
        self.assertEqual(json.loads(overlay.read_text()), skills)
        health = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertEqual(health["failures"], ["Antigravity overlay registration"])
        # Re-enable overlay, disable upstream pstack entry, and add personal + malformed entries
        skills["entries"][0]["enabled"] = True
        skills["entries"][1]["enabled"] = False
        skills["entries"].append({"path": "~/my-skills"})
        skills["entries"].append({"path": []})
        overlay.write_text(json.dumps(skills))
        self.manage("install")
        self.assertEqual(json.loads(overlay.read_text()), skills)
        health = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertEqual(health["failures"], ["Antigravity pstack skills registration"])
        self.manage("uninstall")
        self.assertEqual(json.loads(overlay.read_text())["entries"],
                         [{"path": "~/my-skills"}, {"path": []}])
        self.assertEqual(
            [h["command"] for g in json.loads(settings.read_text())["hooks"]["UserPromptSubmit"] for h in g["hooks"]],
            ["echo keep-prompt"],
        )
        self.assertEqual(
            [h["command"] for h in json.loads(agy_hooks.read_text())["agent-stack-prompt-router"]["PreInvocation"]],
            ["echo keep-agy"],
        )

    def test_malformed_sibling_hook_group_and_array_command(self):
        self.manage("install", SRC)
        settings = self.home / ".claude/settings.json"
        data = json.loads(settings.read_text())
        # Broken sibling group before valid group must not cause order-dependent TypeError in doctor
        data["hooks"]["UserPromptSubmit"].insert(0, {"hooks": None})
        data["hooks"]["UserPromptSubmit"][1]["hooks"].append({"type": "command", "command": ["bad"]})
        settings.write_text(json.dumps(data))
        self.script("doctor")
        self.manage("install")
        self.manage("uninstall")

    def test_t3_isolated_antigravity_profile_wiring(self):
        t3_cfg = self.home / ".t3/userdata/providers/antigravity/profile-abc/config"
        t3_cfg.mkdir(parents=True)
        (t3_cfg / "config.json").write_text('{"plugins":{"swarm":{"enabled":true}}}\n')
        (t3_cfg / "skills.json").write_text('{"inherits":[{"path":"~/.gemini/config/skills.json"}]}\n')
        self.manage("install", SRC)
        self.assertTrue((t3_cfg / "AGENTS.md").exists())
        self.assertTrue((t3_cfg / "plugins/pstack/plugin.json").is_file())
        hooks = json.loads((t3_cfg / "hooks.json").read_text())
        self.assertIn("agent-stack-safety-guard", hooks)
        self.assertIn("agent-stack-verify-fast", hooks)
        self.assertIn("agent-stack-prompt-router", hooks)
        doctor = json.loads(self.script("doctor", "--json").stdout)
        self.assertTrue(doctor["ok"], doctor["failures"])
        self.assertEqual(doctor["guards"], ["antigravity", "claudeAgent", "codex"])
        # Breaking T3 hooks.json must fail doctor
        (t3_cfg / "hooks.json").write_text("{}")
        broken = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertFalse(broken["ok"])
        self.assertTrue(any("profile-abc/config/hooks.json" in f for f in broken["failures"]))
        self.manage("install")
        self.script("doctor")
        self.manage("uninstall")
        self.assertFalse(os.path.lexists(t3_cfg / "AGENTS.md"))
        self.assertFalse(os.path.lexists(t3_cfg / "plugins/pstack"))
        self.assertEqual(json.loads((t3_cfg / "hooks.json").read_text()), {})
        self.assertEqual(json.loads((t3_cfg / "config.json").read_text())["plugins"]["swarm"]["enabled"], True)

    def test_antigravity_skills_migration_malformed_and_custom_root(self):
        # 1. Upgrade from overlay-only skills.json with custom options + personal entry
        overlay = self.home / ".gemini/config/skills.json"
        overlay.parent.mkdir(parents=True, exist_ok=True)
        overlay.write_text(json.dumps({"entries": [
            {"path": "~/.agent-stack/skills", "exclude": ["ui-ux"]},
            {"path": "~/personal-skills"},
        ]}))
        self.manage("install", SRC)
        entries = json.loads(overlay.read_text())["entries"]
        self.assertEqual(entries, [
            {"path": "~/.agent-stack/skills", "exclude": ["ui-ux"]},
            {"path": "~/personal-skills"},
            {"path": "~/.agent-stack/upstream-pstack/skills"},
        ])
        self.script("doctor")
        # 2. Malformed non-list entries must fail loudly without corrupting the file
        bad_raw = json.dumps({"entries": "bad"})
        overlay.write_text(bad_raw)
        res = self.invoke(sys.executable, self.stack / "scripts/manage.py", "install", ok=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(overlay.read_text(), bad_raw)
        health = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertIn("Antigravity overlay registration", health["failures"])
        self.assertIn("Antigravity pstack skills registration", health["failures"])
        # Restore valid entries and uninstall cleanly
        overlay.write_text(json.dumps({"entries": entries}))
        self.manage("uninstall")
        self.assertEqual(json.loads(overlay.read_text())["entries"], [{"path": "~/personal-skills"}])

        # 3. Non-default AGENT_STACK_DIR outside $HOME/.agent-stack (with spaces)
        custom = self.home / "custom dir/estack copy"
        self.stack = custom
        self.env["AGENT_STACK_DIR"] = str(custom)
        self.manage("install", SRC)
        custom_entries = [e["path"] for e in json.loads(overlay.read_text())["entries"]]
        self.assertIn((custom / "skills").as_posix(), custom_entries)
        self.assertIn((custom / "upstream-pstack/skills").as_posix(), custom_entries)
        self.script("doctor")
        self.manage("uninstall")
        self.assertEqual(json.loads(overlay.read_text())["entries"], [{"path": "~/personal-skills"}])

    def test_legacy_unmarked_codex_crlf_upgrade(self):
        bodies = [("current", (SRC / "RULES.md").read_bytes())]
        hist = subprocess.run(["git", "-C", str(SRC), "show", "a289cc2:RULES.md"], capture_output=True)
        if hist.returncode == 0 and hist.stdout:
            bodies.append(("a289cc2", hist.stdout))
        for label, legacy_rules in bodies:
            with self.subTest(revision=label):
                marker = f"<!-- Also see global agent-stack rules at {self.stack / 'RULES.md'} -->".encode()
                body_crlf = legacy_rules.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                self.rules.write_bytes(b"Personal\r\n\r\n" + marker + b"\r\n" + body_crlf + b"Added later\r\n")
                self.manage("install", SRC)
                self.script("doctor")
                self.manage("uninstall")
                self.assertEqual(self.rules.read_bytes(), b"Personal\r\nAdded later\r\n")

    @unittest.skipIf(os.name == "nt", "Requires file symlink privileges")
    def test_reinstall_shared_instructions(self):
        shared = self.home / ".claude/CLAUDE.md"
        shared.parent.mkdir()
        shared.write_bytes(b"Shared rules\n")
        self.rules.symlink_to(shared)
        self.manage("install", SRC)
        self.manage("install")
        self.assertIn("@" + (self.stack / "RULES.md").as_posix(), shared.read_text())
        self.assertIn((self.stack / "RULES.md").read_text(encoding="utf-8").strip(), shared.read_text(encoding="utf-8"))
        self.script("doctor")
        self.manage("uninstall")
        self.assertTrue(self.rules.is_symlink())
        self.assertEqual(shared.read_bytes(), b"Shared rules\n")

    def test_reinstall_after_crlf_conversion(self):
        files = [self.rules, self.home / ".claude/CLAUDE.md", self.home / ".gemini/config/AGENTS.md"]
        for file in files:
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_bytes(b"Personal\n")
        self.manage("install", SRC)
        for file in files:
            file.write_bytes(file.read_text(encoding="utf-8").replace("\n", "\r\n").encode())
        self.manage("install")
        self.assertEqual(self.rules.read_text(encoding="utf-8").count("<!-- estack:begin"), 1)
        self.manage("uninstall")
        for file in files:
            self.assertEqual(file.read_bytes(), b"Personal\r\n")

    def test_reinstall_retires_removed_overlay(self):
        checkout = self.home / "upstream checkout"
        checkout.mkdir()
        for name in ("install.ps1", "install.sh", "uninstall.ps1", "uninstall.sh", "models.json", "RULES.md"):
            shutil.copy2(SRC / name, checkout)
        for name in ("skills", "scripts", "hooks", "assets"):
            shutil.copytree(SRC / name, checkout / name)
        (self.stack / "upstream-pstack/skills").mkdir(parents=True)
        retired = checkout / "skills/retired"
        retired.mkdir()
        (retired / "SKILL.md").write_text("Retired skill")
        self.manage("install", checkout)
        installed = self.stack / "skills/retired"
        (installed / "custom").write_text("local change")
        for tool in (".codex", ".claude"):
            self.assertTrue((self.home / tool / "skills/retired/SKILL.md").is_file())
        retired.rename(checkout / "retired")
        self.manage("install", checkout)
        for tool in (".codex", ".claude"):
            self.assertFalse(os.path.lexists(self.home / tool / "skills/retired"))
        self.assertFalse(installed.exists())
        self.assertTrue(any(p.read_text() == "local change" for p in self.stack.rglob("retired/custom")))
        self.manage("uninstall")

    def test_generation(self):
        self.stack.mkdir()
        config = json.loads((SRC / "models.json").read_text())
        for name in ["pstack-models.md", "ACTIVE-ROLES.md"]:
            shutil.copy2(SRC / name, self.stack)
        config["roles"]["backend_systems"]["primary"]["defaultEffort"] = "high"
        fallback = config["roles"]["ui_visual"]["fallbacks"][0]
        for value in ("max", "ultra", "typo", None):
            with self.subTest(value=value):
                if value:
                    fallback["defaultEffort"] = value
                else:
                    del fallback["defaultEffort"]
                (self.stack / "models.json").write_text(json.dumps(config))
                p = self.invoke(sys.executable, SRC / "scripts/sync-models.py", self.stack, ok=False)
                self.assertNotEqual(p.returncode, 0)
                for name in ["pstack-models.md", "ACTIVE-ROLES.md"]:
                    self.assertEqual((SRC / name).read_bytes(), (self.stack / name).read_bytes())
