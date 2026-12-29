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
        overlay = self.home / ".gemini/config/skills.json"
        data = json.loads(settings.read_text())
        data["hooks"]["PostToolUse"][0]["hooks"][0]["timeout"] = 90
        settings.write_text(json.dumps(data))
        skills = json.loads(overlay.read_text())
        skills["entries"][0]["enabled"] = False
        overlay.write_text(json.dumps(skills))
        self.manage("install")
        self.assertEqual(json.loads(settings.read_text()), data)
        self.assertEqual(json.loads(overlay.read_text()), skills)
        health = json.loads(self.script("doctor", "--json", ok=False).stdout)
        self.assertEqual(health["failures"], ["Antigravity overlay registration"])
        self.manage("uninstall")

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
