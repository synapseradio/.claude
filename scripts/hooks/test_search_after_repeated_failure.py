"""Tests for search-after-repeated-failure.py.

Run them from this directory:

    .venv/bin/python -m pytest scripts/hooks/test_search_after_repeated_failure.py -v

Each test drives the script through stdin the way the hook does, with
CLAUDE_REPEAT_FAILURE_DIR pointing at a temporary directory so no test
touches the real session state.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("search-after-repeated-failure.py")


class RepeatedFailureHook(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.env = dict(os.environ, CLAUDE_REPEAT_FAILURE_DIR=self._tmp.name)

    def run_hook(self, payload) -> dict | None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=self.env,
            check=False,
        )
        assert completed.returncode == 0, completed.stderr
        out = completed.stdout.strip()
        return json.loads(out) if out else None

    def failure(
        self, command="bun test", error="Exit code 1\nCannot find module", **extra
    ) -> dict | None:
        payload = {
            "session_id": "s1",
            "hook_event_name": "PostToolUseFailure",
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "error": error,
        }
        payload.update(extra)
        return self.run_hook(payload)

    def success(self, session_id="s1", **extra) -> dict | None:
        payload = {
            "session_id": session_id,
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls"},
        }
        payload.update(extra)
        return self.run_hook(payload)

    def context(self, result) -> str:
        assert result is not None
        return result["hookSpecificOutput"]["additionalContext"]

    def test_the_first_failure_demands_the_lookup(self) -> None:
        context = self.context(self.failure())
        assert "Read before attempting again" in context
        assert "read the installed artifact and search the live" in context

    def test_the_first_failure_names_no_streak(self) -> None:
        context = self.context(self.failure())
        assert "A tool call failed" in context
        assert "in a row" not in context

    def test_a_second_consecutive_failure_reports_the_streak_length(self) -> None:
        self.failure()
        context = self.context(self.failure())
        assert "2 tool calls have failed in a row" in context
        assert "Stop attempting" in context

    def test_a_success_between_two_failures_clears_the_count(self) -> None:
        self.failure()
        self.success()
        context = self.context(self.failure())
        assert "A tool call failed" in context
        assert "in a row" not in context

    def test_the_reminder_lists_the_failures_it_counted(self) -> None:
        self.failure(command="bun test alpha", error="Exit code 1\nno such flag")
        context = self.context(self.failure(command="bunx vitest alpha", error="Exit code 2\nboom"))
        assert "bun test alpha" in context
        assert "bunx vitest alpha" in context

    def test_a_streak_carrying_one_error_asks_for_that_text_verbatim(self) -> None:
        self.failure(error="Exit code 1\nunknown option --isolate")
        context = self.context(self.failure(error="Exit code 1\nunknown option --isolate"))
        assert "verbatim" in context

    def test_a_streak_carrying_different_errors_skips_the_verbatim_step(self) -> None:
        self.failure(error="Exit code 1\nfirst thing")
        context = self.context(self.failure(error="Exit code 2\nsecond thing"))
        assert "verbatim" not in context

    def test_a_lone_failure_skips_the_verbatim_step(self) -> None:
        context = self.context(self.failure(error="Exit code 1\nunknown option --isolate"))
        assert "verbatim" not in context

    def test_a_bare_exit_code_carries_the_line_under_it(self) -> None:
        context = self.context(self.failure(error="Exit code 1\nunknown option --isolate"))
        assert "unknown option --isolate" in context

    def test_an_error_naming_itself_on_the_first_line_stops_there(self) -> None:
        context = self.context(
            self.failure(error="String to replace not found in file.\nAt line 40 of a diff")
        )
        assert "String to replace not found in file." in context
        assert "At line 40" not in context

    def test_an_error_with_no_text_still_produces_a_reminder(self) -> None:
        context = self.context(self.failure(error=""))
        assert "no error text" in context

    def test_every_reminder_excuses_a_predicted_red_test(self) -> None:
        context = self.context(self.failure(command="bun test", error="Exit code 1\n1 failed"))
        assert "red step you predicted" in context

    def test_every_reminder_excuses_an_error_that_names_its_own_fix(self) -> None:
        context = self.context(
            self.failure(
                command="ruff check .", error="Exit code 1\nSIM105 Use contextlib.suppress"
            )
        )
        assert "names its own fix" in context

    def test_an_interrupt_never_counts_toward_the_streak(self) -> None:
        assert self.failure(is_interrupt=True) is None, "an abort reports no wrong model"
        context = self.context(self.failure())
        assert "in a row" not in context, "the aborted call left no count behind"

    def test_two_sessions_keep_separate_counts(self) -> None:
        self.failure()
        context = self.context(
            self.failure(session_id="s2", command="cargo build", error="Exit code 101")
        )
        assert "in a row" not in context, "another session starts its own streak"

    def test_two_agents_in_one_session_keep_separate_counts(self) -> None:
        # Both events fire for a subagent's tool calls, and every hook call
        # in one session carries the same session_id. agent_id, present only
        # from within a subagent, is what tells the two apart.
        self.failure()
        other = self.failure(agent_id="agent-two", command="cargo build")
        context = self.context(other)
        assert "in a row" not in context, "another agent starts its own streak"

    def test_one_agents_success_leaves_another_agents_streak_standing(self) -> None:
        self.failure()
        self.success(agent_id="agent-two")
        context = self.context(self.failure())
        assert "2 tool calls have failed in a row" in context, (
            "a subagent's success must not clear the main thread's streak"
        )

    def test_a_failing_edit_names_the_file_it_targeted(self) -> None:
        payload = {
            "session_id": "s1",
            "hook_event_name": "PostToolUseFailure",
            "tool_name": "Edit",
            "tool_input": {"file_path": "/repo/src/main.ts"},
            "error": "String to replace not found",
        }
        self.run_hook(payload)
        context = self.context(self.run_hook(payload))
        assert "/repo/src/main.ts" in context


if __name__ == "__main__":
    unittest.main()
