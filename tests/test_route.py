import itertools
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import roster
import route

CFG = json.loads((ROOT / "models.json").read_text())
PROVIDERS = ("codex", "antigravity", "claudeAgent")


class Selection(unittest.TestCase):
    def test_all_provider_subsets(self):
        roster.validate_config(CFG)
        for n in range(4):
            for providers in itertools.combinations(PROVIDERS, n):
                for role in roster.ROLE_ORDER:
                    if role == "review_audit":
                        continue
                    with self.subTest(providers=providers, role=role):
                        result = route.select(CFG, role, providers)
                        self.assertEqual(bool(result["targets"]), bool(providers))
                        if providers:
                            self.assertIn(result["targets"][0]["providerInstanceId"], providers)

    def test_reviewers(self):
        for role in roster.ROLE_ORDER:
            author = CFG["roles"][role]["primary"]
            result = route.select(CFG, "review_audit", PROVIDERS,
                                  author=route.identity(author), high_risk=True)
            self.assertEqual(result["status"], "ready")
            self.assertEqual(len({author["vendor"], *result["vendors"]}), 3)
            self.assertEqual(len(result["targets"]), 2)

    def test_permitted_fallbacks(self):
        previous = "claudeAgent/claude-opus-5-6"
        result = route.select(CFG, "backend_systems", PROVIDERS, attempted=[previous],
                              exclude=["antigravity"], hard=True)
        self.assertEqual(result["targets"], [{"providerInstanceId": "codex",
                          "model": "gpt-6.3-astra", "options": {"reasoningEffort": "xhigh"}}])
        for options in ({"models": []}, {"exclude": ["openai"]}, {"attempted": ["codex/gpt-6.3-astra"]}):
            self.assertEqual(route.select(CFG, "ui_visual", ["codex"], **options)["status"], "unavailable")
        self.assertEqual(route.select(CFG, "backend_systems", PROVIDERS, models=[previous])["targets"][0]["providerInstanceId"], "claudeAgent")

    def test_effort_policies(self):
        for role_name, role in CFG["roles"].items():
            for entry in route.chain(role):
                if entry["provider"] == "claudeAgent":
                    self.assertEqual(entry["defaultEffort"], "xhigh", role_name)
                    self.assertEqual(entry["hardEffort"], "xhigh", role_name)
                elif entry["provider"] == "codex":
                    self.assertEqual(entry["defaultEffort"], "xhigh", role_name)
                    self.assertEqual(entry["hardEffort"], "xhigh", role_name)
                elif entry["provider"] == "antigravity" and entry["vendor"] == "anthropic":
                    self.assertEqual(entry["defaultEffort"], "high", role_name)
                    self.assertEqual(entry["hardEffort"], "high", role_name)
        ui_carbon = route.select(CFG, "ui_visual", ["antigravity"], models=["antigravity/gemini-4-carbon"])
        self.assertEqual(ui_carbon["targets"][0]["options"], {"thought_level": "high"})

    def test_neon_only_orchestrates_and_reviews(self):
        used = {name for name, role in CFG["roles"].items()
                if any(e["model"] == "gemini-4-neon" for e in route.chain(role))}
        self.assertEqual(used, {"orchestrator", "review_audit"})

    def test_never_default_claude_sonnet(self):
        import copy
        for role_name, role in CFG["roles"].items():
            for entry in route.chain(role):
                if entry["vendor"] == "anthropic":
                    self.assertNotIn("sonnet", entry["model"].lower(), role_name)
                    self.assertNotIn("sonnet", (entry.get("alias") or "").lower(), role_name)
                    self.assertIn("opus", entry["model"].lower(), role_name)
        bad_cfg = copy.deepcopy(CFG)
        bad_cfg["roles"]["systems_wingman"]["fallbacks"][0]["model"] = "claude-sonnet-5-6"
        bad_cfg["roles"]["systems_wingman"]["fallbacks"][0]["alias"] = "sonnet"
        with self.assertRaises(ValueError):
            roster.validate_config(bad_cfg)

    def test_reduced_independence(self):
        for author in ["", "unknown", "codex/gpt-6.3-astra"]:
            result = route.select(CFG, "review_audit", ["codex"], author=author)
            self.assertEqual(result["status"], "unavailable")
        result = route.select(CFG, "review_audit", ["codex"], author="codex/gpt-6.3-astra",
                              allow_same_vendor=True)
        self.assertEqual(result["status"], "reduced")
        self.assertEqual(result["vendors"], ["openai"])
        result = route.select(CFG, "review_audit", ["codex"], author="antigravity/gemini-4-neon", high_risk=True)
        self.assertEqual(result["status"], "reduced")
        self.assertEqual(len(result["targets"]), 1)

    def test_second_write_failure_rolls_back(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "models.json").write_text(json.dumps(CFG))
            files = [root / name for name in ("pstack-models.md", "ACTIVE-ROLES.md")]
            for file in files:
                file.write_text("original")
            replace = roster.os.replace

            def interrupted(source, destination):
                if destination == files[1]:
                    raise OSError("interrupted")
                replace(source, destination)

            with mock.patch.object(roster.os, "replace", side_effect=interrupted):
                with self.assertRaises(OSError):
                    roster.sync(root)
            self.assertEqual([file.read_text() for file in files], ["original", "original"])
