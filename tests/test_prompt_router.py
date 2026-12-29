import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HOOK = Path(__file__).resolve().parents[1] / "hooks/prompt-router.py"


def run_hook(payload, cwd=None, hook=HOOK):
    raw = payload if isinstance(payload, (str, bytes)) else json.dumps(payload)
    if isinstance(raw, bytes):
        return subprocess.run(
            [sys.executable, str(hook)],
            input=raw,
            cwd=cwd,
            capture_output=True,
            timeout=5,
        )
    return subprocess.run(
        [sys.executable, str(hook)],
        input=raw,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=5,
    )


class PromptRouter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.empty = self.root / "empty-app"
        self.empty.mkdir()
        self.repo = self.root / "existing-repo"
        self.repo.mkdir()
        (self.repo / ".git").mkdir()
        (self.repo / "package.json").write_text("{}\n", encoding="utf-8")

    def test_antigravity_preinvocation_strict_integer_gate_and_event_check(self):
        res0 = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Build a personal portfolio website for me",
            "cwd": str(self.empty),
        })
        self.assertEqual(res0.returncode, 0, res0.stderr)
        data = json.loads(res0.stdout)
        msg = data["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("new-project", msg)
        self.assertIn("@vercel/analytics", msg)
        self.assertIn("--providers", msg)
        self.assertIn("delegate_task", msg)
        self.assertIn("same-model", msg)

        # Proto3 protojson omits default int32 0 when hookEventName == "PreInvocation"
        res_omitted = run_hook({
            "hookEventName": "PreInvocation",
            "lastUserInput": "Build a personal portfolio website for me",
            "cwd": str(self.empty),
        })
        self.assertEqual(res_omitted.returncode, 0)
        self.assertIn("new-project", json.loads(res_omitted.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"])

        # Follow-ups, explicit non-int/nonzero invocationNum, and wrong event name must all be no-ops
        bad_payloads = [
            {"hookEventName": "PreInvocation", "invocationNum": 1, "lastUserInput": "Build a website", "cwd": str(self.empty)},
            {"hookEventName": "PreInvocation", "invocationNum": None, "lastUserInput": "Build a website", "cwd": str(self.empty)},
            {"hookEventName": "PreInvocation", "invocationNum": False, "lastUserInput": "Build a website", "cwd": str(self.empty)},
            {"hookEventName": "PreInvocation", "invocationNum": 0.0, "lastUserInput": "Build a website", "cwd": str(self.empty)},
            {"hookEventName": "PreInvocation", "invocationNum": "0", "lastUserInput": "Build a website", "cwd": str(self.empty)},
            {"hookEventName": "PostInvocation", "invocationNum": 0, "lastUserInput": "Build a website", "cwd": str(self.empty)},
            {"lastUserInput": "Build a website", "cwd": str(self.empty)},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                res = run_hook(payload)
                self.assertEqual(res.returncode, 0)
                self.assertEqual(json.loads(res.stdout), {})

    def test_empty_subdir_of_nonempty_repo_never_triggers_new_project(self):
        empty_child = self.repo / "packages" / "fresh"
        empty_child.mkdir(parents=True)
        targets = [empty_child]
        if os.name != "nt":
            sym = self.root / "link-to-child"
            sym.symlink_to(empty_child, target_is_directory=True)
            targets.append(sym)
        for target in targets:
            with self.subTest(cwd=target):
                res = run_hook({
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": "Build a new web app here",
                    "cwd": str(target),
                })
                self.assertEqual(res.returncode, 0)
                self.assertNotIn("new-project", res.stdout)

    def test_claude_and_codex_user_prompt_submit_and_short_action_prompts(self):
        for prompt, cwd, expected in (
            ("Build an app", self.empty, "new-project"),
            ("Review my PR", self.repo, "interrogate"),
        ):
            with self.subTest(prompt=prompt):
                res = run_hook({
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": prompt,
                    "cwd": str(cwd),
                })
                self.assertEqual(res.returncode, 0, res.stderr)
                out = json.loads(res.stdout)["hookSpecificOutput"]
                self.assertEqual(out["hookEventName"], "UserPromptSubmit")
                self.assertIn(expected, out["additionalContext"])

    def test_intent_routes_and_valid_route_commands_in_existing_repo(self):
        cases = [
            ("Review this diff before pushing to main", ("interrogate", "--providers")),
            ("Run a security audit on this repository", ("deep-audit", "--providers")),
            ("Compare 3 approaches for caching side by side", ("arena", "--providers")),
            ("Polish the mobile layout and responsive UI styling", ("ui-ux", "--providers", "delegate_task", "matches the main thread")),
            ("Bootstrap this repo and write an AGENTS.md", ("repo-init", "setup-verify-hook.py")),
            ("Show the stack status and provider health", ("estack-status",)),
            ("Should we switch models for backend work?", ("model-refresh",)),
            ("Check upstream pstack for workflow updates", ("stack-radar",)),
            ("Can you implement OAuth refresh token rotation across the API?", ("poteto-mode", "--providers", "delegate_task", "same-model")),
        ]
        for prompt, expected_tokens in cases:
            with self.subTest(prompt=prompt):
                res = run_hook({
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": prompt,
                    "cwd": str(self.repo),
                })
                self.assertEqual(res.returncode, 0)
                ctx = json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"]
                for token in expected_tokens:
                    self.assertIn(token, ctx)

    def test_resume_only_fires_for_session_resume_when_handoff_exists(self):
        prompt = "Pick up where we left off from yesterday"
        res_without = run_hook({"hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(self.repo)})
        self.assertEqual(res_without.stdout.strip(), "")

        handoff = self.repo / ".agents/handoff.md"
        handoff.parent.mkdir(parents=True)
        handoff.write_text("# Handoff\n", encoding="utf-8")
        res_with = run_hook({"hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(self.repo)})
        self.assertIn(".agents/handoff.md", json.loads(res_with.stdout)["hookSpecificOutput"]["additionalContext"])

        # Unrelated question about resuming a download must stay silent
        res_dl = run_hook({"hook_event_name": "UserPromptSubmit", "prompt": "How do I resume a download?", "cwd": str(self.repo)})
        self.assertEqual(res_dl.stdout.strip(), "")

    def test_exclusions_solo_negation_questions_and_dollar_skills(self):
        silent_cases = [
            ("ok", self.repo),
            ("yes", self.repo),
            ("push it", self.repo),
            ("/poteto-mode build a todo app", self.empty),
            ("$tdd add unit tests for auth", self.repo),
            ("Run new-project to scaffold a blog", self.empty),
            ("How do I build a website?", self.empty),
            ("What is a security audit?", self.repo),
            ("Work solo, implement the API and UI changes without delegates", self.repo),
            ("Do not review this diff yet.", self.repo),
            ("Thanks, the build looks great now.", self.repo),
            ("Do a quick one-line refactor in app.ts", self.repo),
            ("Is this pushed to main?", self.repo),
        ]
        for prompt, cwd in silent_cases:
            with self.subTest(prompt=prompt):
                cc = run_hook({"hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(cwd)})
                self.assertEqual(cc.returncode, 0)
                self.assertEqual(cc.stdout.strip(), "")
                agy = run_hook({
                    "hookEventName": "PreInvocation",
                    "invocationNum": 0,
                    "lastUserInput": prompt,
                    "cwd": str(cwd),
                })
                self.assertEqual(agy.returncode, 0)
                self.assertEqual(json.loads(agy.stdout), {})

    def test_pathological_inputs_invalid_utf8_overlong_cwd_and_custom_root(self):
        # 1. 60KB repeated verb must finish in linear time (well under 1s)
        started = time.monotonic()
        res_big = run_hook({
            "hook_event_name": "UserPromptSubmit",
            "prompt": "build " * 10000,
            "cwd": str(self.empty),
        })
        self.assertLess(time.monotonic() - started, 1.5)
        self.assertEqual(res_big.returncode, 0)
        self.assertEqual(res_big.stdout.strip(), "")

        # 2. Invalid UTF-8 bytes fail open cleanly
        bad_bytes = run_hook(b'{"hook_event_name":"UserPromptSubmit","prompt":"Build an app \xff","cwd":"."}')
        self.assertEqual(bad_bytes.returncode, 0)
        self.assertEqual(bad_bytes.stdout.strip(), b"")

        # 3. Overlong path component fails safely without OSError
        res_long_cwd = run_hook({
            "hook_event_name": "UserPromptSubmit",
            "prompt": "Build a new portfolio website",
            "cwd": "/" + ("a" * 10000),
        })
        self.assertEqual(res_long_cwd.returncode, 0)
        self.assertEqual(res_long_cwd.stdout.strip(), "")

        # 4. Custom installation directory with spaces emits resolved stack paths
        custom_root = self.root / "custom stack dir"
        (custom_root / "hooks").mkdir(parents=True)
        custom_hook = custom_root / "hooks/prompt-router.py"
        shutil.copy2(HOOK, custom_hook)
        res_custom = run_hook({
            "hook_event_name": "UserPromptSubmit",
            "prompt": "Build a new portfolio website",
            "cwd": str(self.empty),
        }, hook=custom_hook)
        self.assertEqual(res_custom.returncode, 0)
        ctx = json.loads(res_custom.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(custom_root.as_posix(), ctx)
        self.assertNotIn("~/.agent-stack", ctx)

        # 5. Malformed JSON & CLI mode
        bad = run_hook("{not json")
        self.assertEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout.strip(), "")
        cli = subprocess.run(
            [sys.executable, str(HOOK), "--prompt", "Build a new web app", "--cwd", str(self.empty)],
            text=True, capture_output=True, timeout=5,
        )
        self.assertEqual(cli.returncode, 0)
        self.assertIn("new-project", cli.stdout)

    def test_t3_code_envelope_handoff_and_delegated_child_handling(self):
        # 1. T3 Code wraps user prompts after >5KB of <t3_code_instructions>
        wrapped = (
            "<USER_REQUEST>\n<t3_code_instructions>\n"
            + ("T3 orchestration boilerplate. " * 220)
            + "\n</t3_code_instructions>\n\n<user_request>\n"
            + "Build a personal portfolio website for me\n"
            + "</user_request>\n</USER_REQUEST>"
        )
        res = run_hook({"hookEventName": "PreInvocation", "lastUserInput": wrapped, "cwd": str(self.empty)})
        self.assertEqual(res.returncode, 0)
        self.assertIn("new-project", json.loads(res.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"])

        # 2. Context handoff extracts only the final User message (ignoring historical prompts)
        handoff_wrapped = (
            "<USER_REQUEST>\n<user_request>\nContext handoff...\n"
            "Build a personal portfolio website\n\nUser message:\nContinue\n"
            "</user_request>\n</USER_REQUEST>"
        )
        res_h = run_hook({"hookEventName": "PreInvocation", "lastUserInput": handoff_wrapped, "cwd": str(self.empty)})
        self.assertEqual(json.loads(res_h.stdout), {})

        # 3. Delegated T3 child briefs are not re-routed
        child_wrapped = (
            "<USER_REQUEST>\n<user_request>\n"
            "[T3 Code: the agent in T3 thread \"abc\" sent this message, not the user.]\n\n"
            "Build a personal portfolio website\n</user_request>\n</USER_REQUEST>"
        )
        res_c = run_hook({"hookEventName": "PreInvocation", "lastUserInput": child_wrapped, "cwd": str(self.empty)})
        self.assertEqual(json.loads(res_c.stdout), {})


if __name__ == "__main__":
    unittest.main()
