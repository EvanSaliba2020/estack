import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("digest", SCRIPTS / "radar-digest.py")
digest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(digest)


class Radar(unittest.TestCase):
    def test_offline_and_failed_fetch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            child = root / "upstream-pstack"
            child.mkdir()

            def git(*args):
                subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=t@example.invalid",
                                "-c", "commit.gpgsign=false", *args], cwd=child, capture_output=True, check=True)

            def inspect(offline):
                status = digest.check_upstream_pstack(root, offline)
                text = digest.render_markdown(status, {"ok": True, "passed": 1, "total": 1, "failures": []},
                                              digest.summary_for_stack(root, ledger=root / "empty"))
                return status, text

            git("init", "-q")
            git("commit", "-qm", "local", "--allow-empty")
            missing, text = inspect(True)
            self.assertEqual(missing["state"], "history_unavailable")
            self.assertNotIn("Up to date", text)
            git("update-ref", "refs/remotes/origin/main", "HEAD")
            cached, text = inspect(True)
            self.assertEqual(cached["state"], "cached")
            self.assertIn("Up to date", text)
            self.assertFalse((child / ".git/FETCH_HEAD").exists())
            git("remote", "add", "origin", str(root / "missing"))
            failed, text = inspect(False)
            self.assertEqual(failed["state"], "fetch_failed")
            self.assertNotIn("Up to date", text)
            git("remote", "set-url", "origin", str(child))
            git("branch", "-M", "main")
            current, text = inspect(False)
            self.assertEqual(current["state"], "fetched")
            self.assertIn("Up to date", text)
