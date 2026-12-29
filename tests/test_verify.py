import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "verify-fast.py"
SETUP = ROOT / "scripts" / "setup-verify-hook.py"


def patch(*lines):
    command = "\n".join(["*** Begin Patch", *lines, "*** End Patch"])
    return {"tool_name": "apply_patch", "tool_input": {"command": command}}


def check(name, *extensions):
    return {"name": name, "extensions": extensions, "command": f"echo {name}>>runs.txt"}


class VerifyFast(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name).resolve()
        (self.repo / ".git").mkdir()

    def invoke(self, *args, event=None, script=HOOK):
        return subprocess.run(
            [sys.executable, "-B", str(script), *args], cwd=self.repo,
            input=json.dumps(event) if event is not None else "", text=True,
            capture_output=True, timeout=10,
        )

    def configure(self, data, root=None):
        path = (root or self.repo) / ".agents" / "verify-fast.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def runs(self, root=None):
        path = (root or self.repo) / "runs.txt"
        return path.read_text().splitlines() if path.exists() else []

    def test_generated_python_check_and_edit_contracts(self):
        bad = self.repo / "bad.py"
        bad.write_text("def broken(:\n", encoding="utf-8")
        self.invoke(script=SETUP).check_returncode()
        codex = patch("*** Add File: bad.py", "+def broken(:")
        claude = {"tool_name": "Edit", "tool_input": {"file_path": str(bad)}}
        gemini = {"toolCall": {"name": "edit_file", "args": {"Path": "bad.py"}}}
        for event in (codex, claude):
            with self.subTest(event=event):
                result = self.invoke(event=event)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("bad.py", result.stderr)
                self.assertIn("FAILED", result.stderr)
        result = self.invoke(event=gemini)
        self.assertEqual(result.returncode, 0)
        self.assertIn("bad.py", json.loads(result.stdout)["overwriteResult"])
        self.assertEqual(self.invoke("--run-all").returncode, 1)

        bad.write_text("x = 1\n", encoding="utf-8")
        for event in (patch("*** Update File: bad.py", "@@", "-def broken(:", "+x = 1"), claude, gemini):
            result = self.invoke(event=event)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertEqual(result.stdout.strip(), "{}" if event == gemini else "")
        result = self.invoke("--run-all")
        self.assertEqual(result.returncode, 0)
        self.assertIn("verify-fast OK", result.stdout)

    def test_mixed_patch_runs_each_matching_check_once(self):
        self.configure({"checks": [check("python", "PY"), check("both", ".py", ".ts"),
                                   check("ts", "ts"), check("rust", "rs"), check("all")]})
        result = self.invoke(event=patch(
            "*** Add File: one file.PY", "+*** Delete File: fake.rs",
            "*** Update File: two.py", "@@", "-a", "+b", "*** Delete File: gone/sub/file.ts",
        ))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(self.runs(), ["python", "both", "ts", "all"])

    def test_move_and_deleted_parent_resolve_in_each_repo(self):
        first = self.repo / "first"
        second = self.repo / "second"
        for root in (first, second):
            self.configure({"checks": [check("py", "py"), check("js", "js"), check("other", "md"), check("all")]}, root)
        self.configure({"checks": [check("wrong")]})
        event = patch("*** Update File: ../first/old.py", "*** Move to: ../second/new.js",
                      "@@", "-a", "+b", f"*** Delete File: {first / 'missing' / 'old.md'}",
                      "*** Add File: ../second/extra.md", "+ok")
        event["cwd"] = str(first)
        result = self.invoke(event=event)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(self.runs(first), ["py", "other", "all"])
        self.assertEqual(self.runs(second), ["js", "other", "all"])
        self.assertEqual(self.runs(), [])

    def test_nested_git_boundary_and_missing_directories(self):
        self.configure({"checks": [check("parent")]})
        (self.repo / "child" / ".git").mkdir(parents=True)
        result = self.invoke(event=patch("*** Delete File: child/gone/sub/old.py"))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        self.assertEqual(self.runs(), [])

    def test_reports_failures_from_both_repos(self):
        for name in ("first", "second"):
            self.configure({"checks": [{"name": name, "command": "exit 1", "extensions": ["py"]}]},
                           self.repo / name)
        result = self.invoke(event=patch("*** Delete File: first/gone.py", "*** Delete File: second/gone.py"))
        self.assertEqual(result.returncode, 2)
        for name in ("first", "second"):
            self.assertIn(name, result.stderr)

    def test_unknown_events_never_trigger_unfiltered_commands(self):
        self.configure({"checks": [check("unexpected")]})
        for event in ([], {}, {"tool_input": {"command": "echo hi"}},
                      {"tool_input": {"path": "bad\x00.py"}},
                      {"tool_input": {"path": "bad\x00/file.py"}},
                      {"tool_input": {"command": "*** Begin Patch\n*** Add File: broken.py"}},
                      {"toolCall": {"args": []}}):
            with self.subTest(event=event):
                result = self.invoke(event=event)
                self.assertEqual(result.returncode, 0)
                self.assertIn("skipped", result.stderr.lower())
                self.assertEqual(self.runs(), [])
        result = self.invoke(event=patch("*** Delete File: Makefile"))
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.runs(), ["unexpected"])

    def test_dormant_disabled_and_errored_events(self):
        event = {"toolCall": {"args": {"TargetFile": "a.py"}}}
        for data in (None, {"enabled": False, "checks": [check("disabled")]},
                     {"checks": [check("failed_edit")]}):
            if data:
                self.configure(data)
            if data and data.get("enabled", True):
                event["error"] = "edit failed"
            else:
                result = self.invoke("--run-all")
                self.assertNotIn("verify-fast OK", result.stdout)
                unknown = self.invoke(event={})
                self.assertEqual((unknown.returncode, unknown.stdout, unknown.stderr), (0, "", ""))
            result = self.invoke(event=event)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr), (0, "{}", ""))
        self.assertEqual(self.runs(), [])

    def test_empty_and_unmatched_checks_are_explicit_skips(self):
        setup = self.invoke(script=SETUP)
        setup.check_returncode()
        self.assertIn("skipped", (setup.stdout + setup.stderr).lower())
        manual = self.invoke("--run-all")
        self.assertIn("skipped", (manual.stdout + manual.stderr).lower())
        self.assertNotIn("verify-fast OK", manual.stdout)
        self.configure({"checks": [check("js", ".js")]})
        result = self.invoke(event={"tool_input": {"path": "ignored.py"}})
        self.assertEqual(result.returncode, 0)
        self.assertIn("skipped", result.stderr.lower())
        self.assertEqual(self.runs(), [])

    def test_invalid_configs_are_errors_before_running_commands(self):
        valid = check("unexpected")
        for data in ("{unfinished", [], {}, {"checks": "bad"}, {"checks": [valid, {}]},
                     {"checks": [{"command": "exit 0", "extensions": "py"}]},
                     {"timeoutSeconds": -1, "checks": [valid]}):
            with self.subTest(data=data):
                self.configure(data)
                manual = self.invoke("--run-all")
                self.assertEqual(manual.returncode, 1)
                self.assertIn("verify-fast.json", manual.stderr)
                self.assertNotIn("verify-fast OK", manual.stdout)
                event = self.invoke(event={"tool_input": {"path": "file.py"}})
                self.assertEqual(event.returncode, 2)
                self.assertIn("verify-fast.json", event.stderr)
                self.assertEqual(self.runs(), [])

    def test_one_deadline_across_checks_and_repos(self):
        slow = {"command": f'"{sys.executable}" -c "import time; time.sleep(0.65)"'}
        with self.subTest(mode="manual"):
            self.configure({"timeoutSeconds": 1, "checks": [slow, slow, check("late")]})
            result = self.invoke("--run-all")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("timed out", result.stderr.lower())
            self.assertEqual(self.runs(), [])
        self.configure({"timeoutSeconds": 1, "checks": [slow]}, self.repo / "first")
        self.configure({"timeoutSeconds": 1, "checks": [slow, check("late")]}, self.repo / "second")
        event = patch("*** Delete File: first/a.py", "*** Delete File: second/b.py")
        result = self.invoke(event=event)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("timed out", result.stderr.lower())
        self.assertEqual(self.runs(self.repo / "second"), [])


if __name__ == "__main__":
    unittest.main()
