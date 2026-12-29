"""Exercise the scorecard CLI and the shared dashboard API on isolated stacks."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "telemetry.py"
spec = importlib.util.spec_from_file_location("estack_telemetry", SCRIPT)
telemetry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(telemetry)


class TelemetryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.stack = Path(tmp.name)
        self.ledger = self.stack / "telemetry.jsonl"
        env = patch.dict(os.environ, AGENT_STACK_DIR=str(self.stack), ESTACK_TELEMETRY_FILE="")
        env.start()
        self.addCleanup(env.stop)

    def cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True, timeout=15
        )
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return result.stdout

    def summary(self):
        return json.loads(self.cli("summary", "--json"))

    def write(self, *events):
        with self.ledger.open("w", encoding="utf-8") as ledger:
            for event in events:
                ledger.write(json.dumps({"ts": telemetry.utc_now_iso(), **event}) + "\n")

    def test_required_fields_checked_before_append(self):
        ids = ["--task-id", "T", "--attempt-id", "A"]
        for args in [
            ["arena_win", "--model", "x"],
            ["arena_win", *ids],
            ["failover", *ids, "--from-model", "x"],
            ["review_catch", *ids, "--author", "x"],
            ["task_complete", *ids, "--outcome", "pass", "--verification", "pass"],
            ["unstick", "--task-id", "T"],
            ["review_catch", "--attempt-id", "A"],
            ["failover", "--task-id", " ", "--attempt-id", "A"],
            ["task_complete", *ids, "--model", "x", "--outcome", "pass"],
            ["task_complete", *ids, "--model", "x", "--verification", "pass"],
            ["task_complete", *ids, "--model", "x", "--outcome", "ok", "--verification", "pass"],
            ["task_complete", *ids, "--model", "x", "--outcome", "pass", "--verification", "ok"],
        ]:
            with self.subTest(args=args):
                self.cli("record", *args, success=False)
        self.assertFalse(self.ledger.exists())

    def test_attempt_outcomes_and_replays(self):
        for attempt, outcome, verification in [
            ("1", "fail", "skipped"),
            ("2", "pass", "pass"),
            ("2", "pass", "pass"),
            ("3", "cancelled", "skipped"),
            ("4", "pass", "skipped"),
            ("5", "pass", "fail"),
        ]:
            self.cli("record", "task_complete", "--task-id", "T", "--attempt-id", attempt,
                     "--model", "x", "--outcome", outcome, "--verification", verification)
        self.cli("record", "failover", "--task-id", "T", "--attempt-id", "1", "--from-model", "x", "--to-model", "y")
        self.cli("record", "arena_win", "--task-id", "Q", "--attempt-id", "1", "--model", "x")
        summary = self.summary()
        self.assertEqual(summary["counts"]["task_complete"], 5)
        self.assertEqual(summary["totalEvents"], 7)
        self.assertEqual(len(summary["recent"]), 7)
        results = {ev["attempt_id"]: ev["result"] for ev in summary["recent"] if ev["type"] == "task_complete"}
        self.assertEqual(results, {"1": "fail", "2": "pass", "3": "cancelled", "4": "unknown", "5": "fail"})
        coverage = summary["coverage"]
        self.assertEqual(coverage["duplicates"], 1)
        self.assertEqual(coverage["attempts"], 6)
        self.assertEqual(coverage["completed"], 5)
        by_model = {row["model"]: row for row in summary["models"]}
        self.assertEqual(by_model["y"]["failoversIn"], 1)
        row = by_model["x"]
        self.assertEqual(row["tasks"], 5)
        for key, value in dict(passes=1, fails=2, cancelled=1, unknown=1, verified=2, skipped=3).items():
            self.assertEqual(row[key], value)
            self.assertEqual(coverage[key], value)
        self.assertEqual(row["passRate"], 33)
        self.assertEqual(summary["signals"], [])

    def test_missing_fields_never_create_success(self):
        task = dict(type="task_complete", model="x", task_id="T", attempt_id="1")
        self.write(task, dict(task, attempt_id="2", outcome="pass"),
                   dict(task, attempt_id="3", verification="pass"),
                   dict(task, task_id=None, outcome="pass", verification="pass"),
                   dict(task, attempt_id=[], outcome="pass", verification="pass"))
        summary = self.summary()
        row, = summary["models"]
        self.assertEqual(row["passes"], 0)
        self.assertEqual(row["unknown"], 5)
        self.assertIsNone(row["passRate"])
        self.assertEqual(summary["coverage"]["missingIds"], 2)
        self.assertEqual(summary["coverage"]["unknown"], 5)
        self.assertEqual(summary["signals"], [])

    def test_conflicting_completion_is_unknown_in_either_order(self):
        good = dict(type="task_complete", model="x", task_id="T", attempt_id="A",
                    outcome="pass", verification="pass")
        bad = dict(good, outcome="fail", verification="fail")
        for pair in [(good, bad), (bad, good)]:
            self.write(*pair)
            summary = self.summary()
            self.assertEqual(summary["counts"]["task_complete"], 1)
            self.assertEqual(summary["coverage"]["conflicts"], 1)
            self.assertEqual(summary["coverage"]["unknown"], 1)
            self.assertIsNone(summary["models"][0]["passRate"])

    def test_vendor_counts_require_unambiguous_registry_matches(self):
        role = {
            "primary": dict(provider="host", model="a", alias="alpha", vendor="one"),
            "fallbacks": [
                dict(provider="other", model="b", vendor="one"),
                dict(provider="other", model="a", vendor="two"),
            ],
            "highRiskSecondAdversary": dict(provider="host", model="c", vendor="two"),
        }
        (self.stack / "models.json").write_text(json.dumps({"roles": {"test": role}}))
        reviews = [dict(type="review_catch", task_id="T", attempt_id=str(i),
                        author=author, reviewer="host/a", severity="high")
                   for i, author in enumerate(["host/a", "other/b", "host/c", "a", "missing/a"])]
        unstick = dict(type="unstick", task_id="T", attempt_id="1",
                       from_model="other/a", to_model="alpha")
        self.write(*reviews, reviews[2], unstick, unstick,
                   dict(unstick, attempt_id="2", from_model="b"),
                   dict(unstick, attempt_id="3", from_model="missing"))
        summary = self.summary()
        self.assertEqual(summary["crossVendor"], {"review_catch": 1, "unstick": 1})
        self.assertEqual(summary["sameVendor"], {"review_catch": 2, "unstick": 1})
        self.assertEqual(summary["unknownVendor"], {"review_catch": 2, "unstick": 1})
        self.assertEqual(summary["severity"]["high"], 5)
        rows = {row["model"]: row for row in summary["models"]}
        self.assertEqual(rows["host/a"]["bugsCaught"], 5)
        self.assertEqual(rows["host/a"]["crossVendorCatches"], 1)
        self.assertEqual(rows["alpha"]["crossVendorUnsticks"], 1)
        self.assertEqual(summary["signals"], [])

    def test_absent_or_broken_registry_and_legacy_rows_cannot_prove_diversity(self):
        self.write(*[dict(type="review_catch", author="a", reviewer="b", task_id="T", attempt_id=i)
                     for i in ["1", "2", None]])
        for data in (None, "{", '{"roles": []}'):
            if data:
                (self.stack / "models.json").write_text(data)
            summary = self.summary()
            self.assertEqual(summary["signals"], [])
            self.assertEqual(summary["unknownVendor"]["review_catch"], 3)
            self.assertEqual(summary["crossVendor"]["review_catch"], 0)

    def test_explicit_stack_owns_registry_even_with_external_ledger(self):
        role = {
            "primary": dict(provider="p", model="m", vendor="one"),
            "fallbacks": [dict(provider="p", model="n", vendor="two")],
        }
        (self.stack / "models.json").write_text(json.dumps({"roles": {"test": role}}))
        self.write(dict(type="review_catch", author="p/m", reviewer="p/n", task_id="T", attempt_id="1"),
                   dict(type="review_catch", author="p/m", reviewer="p/n"))
        external = self.stack / "other" / "events.jsonl"
        external.parent.mkdir()
        self.ledger.rename(external)
        with patch.dict(os.environ, ESTACK_TELEMETRY_FILE=str(external)):
            expected = self.summary()
            self.assertEqual(expected["crossVendor"]["review_catch"], 1)
            self.assertEqual(expected["unknownVendor"]["review_catch"], 1)
            with patch.dict(os.environ, AGENT_STACK_DIR=str(external.parent)):
                self.assertEqual(telemetry.summary_for_stack(self.stack), expected)
                self.assertEqual(self.summary()["unknownVendor"]["review_catch"], 2)

    def test_stack_override_window_and_cli_parity(self):
        self.write(dict(type="arena_win", task_id="T", attempt_id="1", model="x"),
                   dict(type="arena_win", task_id="T", attempt_id="2", ts="2001-01-01T00:00:00"))
        latest = self.summary()
        self.assertEqual(latest["totalEvents"], 1)
        self.assertEqual(telemetry.summary_for_stack(self.stack), latest)
        other = self.stack / "other"
        with patch.dict(os.environ, AGENT_STACK_DIR=str(other)):
            self.assertEqual(telemetry.summary_for_stack(self.stack), latest)
            self.assertEqual(self.summary()["totalEvents"], 0)
        with patch.dict(os.environ, ESTACK_TELEMETRY_FILE=str(other / "override.jsonl")):
            self.assertEqual(telemetry.summary_for_stack(self.stack)["totalEvents"], 0)
            self.cli("record", "arena_win", "--task-id", "Q", "--attempt-id", "1", "--model", "y")
            self.assertEqual(telemetry.summary_for_stack(self.stack), self.summary())
            self.assertEqual(self.summary()["models"][0]["model"], "y")
            all_time = json.loads(self.cli("--ledger", str(self.ledger), "summary", "--json", "--days", "0"))
        self.assertEqual(all_time["totalEvents"], 2)
        self.assertEqual(telemetry.summary_for_stack(self.stack, days=0), all_time)


if __name__ == "__main__":
    unittest.main()
