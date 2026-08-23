#!/usr/bin/env python3

import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "skills" / "unity-git" / "scripts" / "git_command_guard.py"


def invoke(command):
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    return subprocess.run(
        [sys.executable, str(GUARD)],
        input=json.dumps(event),
        text=True,
        capture_output=True,
        check=False,
    )


class GuardTests(unittest.TestCase):
    def assert_allowed(self, command):
        result = invoke(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def assert_denied(self, command):
        result = invoke(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        decision = payload["hookSpecificOutput"]
        self.assertEqual(decision["hookEventName"], "PreToolUse")
        self.assertEqual(decision["permissionDecision"], "deny")

    def test_allows_non_git_command_without_approving_it(self):
        self.assert_allowed("python3 --version")

    def test_allows_narrow_bootstrap_commands(self):
        self.assert_allowed("git --version")
        self.assert_allowed(
            "git --no-pager -c core.fsmonitor=false rev-parse --show-toplevel"
        )
        self.assert_allowed(
            "git --no-pager -c core.fsmonitor=false -c submodule.recurse=false "
            "status --porcelain=v2 --branch -z"
        )

    def test_requires_safe_status_and_diff_flags(self):
        self.assert_denied("git status --short")
        self.assert_denied("git diff -- file.txt")
        self.assert_allowed(
            "git --no-pager -c core.fsmonitor=false diff "
            "--no-ext-diff --no-textconv -- file.txt"
        )

    def test_blocks_destructive_and_history_rewriting_commands(self):
        self.assert_denied("git clean -fdx")
        self.assert_denied("git reset --hard")
        self.assert_denied("git rebase main")
        self.assert_denied("git commit --amend -m rewrite")
        self.assert_denied("git commit --no-verify -m bypass")
        self.assert_denied("git commit -an -m bypass")

    def test_blocks_aliases_and_broad_staging(self):
        self.assert_denied("git malicious-alias")
        self.assert_denied("git add .")
        self.assert_denied("git add -- :/")
        self.assert_allowed("git add -- Assets/UI/Panel.prefab Assets/UI/Panel.prefab.meta")

    def test_requires_one_explicit_push_ref(self):
        self.assert_denied("git push")
        self.assert_denied("git push --force origin main")
        self.assert_denied("git push --no-follow-tags origin main")
        self.assert_denied(
            "git push --no-follow-tags https://example.invalid/repo.git "
            "refs/heads/topic:refs/heads/topic"
        )
        self.assert_allowed(
            "git push --no-follow-tags --set-upstream origin "
            "refs/heads/feature/ui:refs/heads/feature/ui"
        )

    def test_blocks_shell_wrapping_and_unsafe_inline_config(self):
        self.assert_denied("git status && git push origin main")
        self.assert_denied("env git status")
        self.assert_denied(r"g\it status")
        self.assert_denied("git -c core.hooksPath=/dev/null commit -m bypass")

    def test_malformed_hook_input_fails_closed(self):
        result = subprocess.run(
            [sys.executable, str(GUARD)],
            input="not-json",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid hook JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
