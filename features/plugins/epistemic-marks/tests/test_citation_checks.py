"""Tests for the citation checks inside the Stop, SubagentStop and handback passes, run from the plugin root.

    uv run --no-project --python 3.14 python -m unittest discover -s tests -p test_citation_checks.py -v

Each test drives the hook's entrypoint in this process the way the harness
does, under an isolated environment. The URL fetch is a stub at the opener
seam, so no test reaches the network.
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import (
    PLUGIN_ROOT,
    VERIFY_MARKS,
    hook_output,
    isolated_environment,
    load_entrypoint,
    required,
    run_hook,
    user_text,
)

from epistemic_marks import urls
from epistemic_marks.ledger import prepare, state_path, write_turn
from epistemic_marks.messages import CAPPED_HEADING, REPORT_FLAG_HEADING, UNMARKED_HEADING


def assistant_entry(text: str, uuid: str) -> str:
    return json.dumps(
        {
            "type": "assistant",
            "uuid": uuid,
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
        }
    )


def handback_call(report: str, uuid: str) -> str:
    block = {
        "type": "tool_use",
        "id": "t1",
        "name": "SubagentHandback",
        "input": {"message": report},
    }
    return json.dumps(
        {"type": "assistant", "uuid": uuid, "message": {"role": "assistant", "content": [block]}}
    )


def hook_feedback(text: str) -> str:
    return json.dumps(
        {"type": "user", "isMeta": True, "message": {"role": "user", "content": text}}
    )


def answering(status: int) -> urls.Opener:
    def opener(method: str, url: str, timeout: float) -> int:
        return status

    return opener


def unreachable(method: str, url: str, timeout: float) -> int:
    raise urls.Unreachable(url)


class CitationCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve()
        self.work = self.root / "work"
        self.work.mkdir()
        (self.work / "real.py").write_text("one\ntwo\nthree\n")
        self.state = self.root / "state"
        self.env = isolated_environment(self.root / "home", state_dir=self.state)
        self.entrypoint = load_entrypoint(VERIFY_MARKS)

    def transcript(self, *lines: str, name: str = "session.jsonl") -> str:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n")
        return str(path)

    def run_pass(self, payload: dict, *args: str) -> dict | None:
        code, out, err = run_hook(payload, *args, env=self.env, in_process=True)
        assert code == 0, err
        return hook_output(out)

    def stop(self, message: str, *, opener=None, **extra) -> dict | None:
        payload = {
            "stop_hook_active": False,
            "last_assistant_message": message,
            "cwd": str(self.work),
            "session_id": "s",
            **extra,
        }
        if opener is None:
            return self.run_pass(payload)
        with mock.patch.object(urls, "public_opener", opener):
            return self.run_pass(payload)


class ACitationThatNamesNoSourceBlocksTheReply(CitationCase):
    def test_a_path_that_does_not_exist_is_named_in_the_block(self) -> None:
        result = required(self.stop("The loader lives in `src/loader.py:40`."))
        assert result["decision"] == "block"
        assert "src/loader.py:40" in result["reason"]

    def test_a_path_holding_the_cited_line_passes(self) -> None:
        assert self.stop("The loader lives in `real.py:3`.") is None

    def test_a_path_past_the_end_of_its_file_is_named_with_the_lines_it_holds(self) -> None:
        result = required(self.stop("The loader lives in `real.py:9`."))
        assert "real.py:9" in result["reason"]
        assert "holds 3 lines" in result["reason"]

    def test_a_delegate_report_is_checked_like_a_reply(self) -> None:
        payload = {
            "stop_hook_active": False,
            "last_assistant_message": "See `src/loader.py:40`.",
            "cwd": str(self.work),
        }
        result = required(self.run_pass(payload, "--delegate"))
        assert result["decision"] == "block"
        assert "src/loader.py:40" in result["reason"]

    def test_a_url_answering_404_blocks_and_names_the_url(self) -> None:
        result = required(
            self.stop("Documented at https://docs.a.org/gone.", opener=answering(404))
        )
        assert result["decision"] == "block"
        assert "https://docs.a.org/gone" in result["reason"]

    def test_a_url_that_cannot_be_reached_blocks(self) -> None:
        result = required(self.stop("Documented at https://docs.a.org/page.", opener=unreachable))
        assert result["decision"] == "block"
        assert "https://docs.a.org/page" in result["reason"]

    def test_a_url_behind_a_wall_or_found_passes(self) -> None:
        for status in (403, 200):
            with self.subTest(status=status):
                assert (
                    self.stop("Documented at https://docs.a.org/page.", opener=answering(status))
                    is None
                )

    def test_a_mark_and_a_dead_citation_in_one_first_pass_come_back_in_one_block(self) -> None:
        result = required(
            self.stop("The count is 12 [?].\nThe loader lives in `src/loader.py:40`.")
        )
        assert result["decision"] == "block"
        assert "The count is 12 [?]." in result["reason"]
        assert "src/loader.py:40" in result["reason"]


class TheCitationFindingsShareTheTurnsBlockCap(CitationCase):
    def test_after_two_blocks_a_dead_citation_rides_as_context_and_blocks_nothing(self) -> None:
        assert prepare(self.state)
        write_turn(state_path(self.state, "s-stop-sent"), [], 2)
        result = required(self.stop("See `src/loader.py:40`.", stop_hook_active=True))
        assert "decision" not in result
        context = result["hookSpecificOutput"]["additionalContext"]
        assert CAPPED_HEADING in context
        assert "src/loader.py:40" in context


class ALineSentBackForItsSourceMustReturnWithOne(CitationCase):
    DRAFT = "The cache key changed [?]."

    def second_pass(self, rewrite: str, **extra) -> dict | None:
        transcript = self.transcript(user_text("why?"), assistant_entry(self.DRAFT, "u-draft"))
        first = required(self.stop(self.DRAFT, transcript_path=transcript))
        assert first["decision"] == "block"
        Path(transcript).write_text(
            Path(transcript).read_text()
            + hook_feedback("Stop hook feedback: unchecked claims.")
            + "\n"
        )
        return self.stop(rewrite, stop_hook_active=True, transcript_path=transcript, **extra)

    def test_a_returned_line_with_its_mark_gone_and_no_source_draws_the_check_one_group(
        self,
    ) -> None:
        result = required(self.second_pass("The cache key changed."))
        assert result["decision"] == "block"
        assert UNMARKED_HEADING in result["reason"]
        assert "The cache key changed." in result["reason"]

    def test_a_returned_line_with_a_source_that_exists_passes(self) -> None:
        assert self.second_pass("The cache key changed (`real.py:2`).") is None

    def test_a_returned_line_with_a_source_that_does_not_exist_draws_the_dead_citation_group(
        self,
    ) -> None:
        result = required(self.second_pass("The cache key changed (`gone.py:2`)."))
        assert "gone.py:2" in result["reason"]
        assert UNMARKED_HEADING not in result["reason"]

    def test_a_claim_cut_from_the_reply_passes(self) -> None:
        assert self.second_pass("The build is green.") is None


class ALineReferenceAfterANamedFileCitesThatFile(CitationCase):
    PARAGRAPH = (
        "One defect is visible in the code already. The key pattern"
        ' `user:*` (`:17`) is matched with `cache.lookup(KEY)` (`:51`). So the "key is'
        ' cached" check at `:52` passes, `.read()` at `:54` then succeeds, so `:59`'
        " passes too. The run would then stop at `:66`."
    )

    def setUp(self) -> None:
        super().setUp()
        (self.work / "store.py").write_text("".join(f"line {n}\n" for n in range(1, 71)))
        self.spec = str(self.work / "store.py")

    def second_pass(self, rewrite: str) -> dict | None:
        draft = f"{self.PARAGRAPH} [?]"
        transcript = self.transcript(user_text("why?"), assistant_entry(draft, "u-draft"))
        first = required(self.stop(draft, transcript_path=transcript))
        assert first["decision"] == "block"
        Path(transcript).write_text(
            Path(transcript).read_text()
            + hook_feedback("Stop hook feedback: unchecked claims.")
            + "\n"
        )
        return self.stop(rewrite, stop_hook_active=True, transcript_path=transcript)

    def test_a_returned_line_citing_by_line_number_after_the_file_was_named_passes(self) -> None:
        result = self.second_pass(f"The spec is `{self.spec}`.\n\n{self.PARAGRAPH}")
        assert result is None, result

    def test_a_line_past_the_end_of_the_named_file_is_named_with_that_file(self) -> None:
        result = required(self.stop(f"The spec is `{self.spec}`.\n\nThe selector sits at `:99`."))
        assert f"{self.spec}:99" in result["reason"]
        assert "holds 70 lines" in result["reason"]

    def test_a_returned_line_citing_by_line_number_with_no_file_named_draws_the_group(
        self,
    ) -> None:
        result = required(self.second_pass(self.PARAGRAPH))
        assert UNMARKED_HEADING in result["reason"]


class AHandbackReportIsCheckedForCitations(CitationCase):
    REPORT = "I found the loader in `src/loader.py:40`."

    def handback(self, message: str, **extra) -> dict | None:
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "SubagentHandback",
            "tool_input": {"message": message, "note": "kept"},
            "agent_id": "one",
            "session_id": "s",
            "cwd": str(self.work),
            **extra,
        }
        return self.run_pass(payload, "--handback")

    def test_a_report_citing_a_missing_path_is_denied_below_the_cap(self) -> None:
        specific = required(self.handback(self.REPORT))["hookSpecificOutput"]
        assert specific["permissionDecision"] == "deny"
        assert "src/loader.py:40" in specific["permissionDecisionReason"]

    def test_at_the_cap_the_report_is_allowed_with_the_findings_at_its_head(self) -> None:
        for attempt in range(2):
            denied = required(self.handback(self.REPORT))
            assert denied["hookSpecificOutput"]["permissionDecision"] == "deny", attempt
        specific = required(self.handback(self.REPORT))["hookSpecificOutput"]
        assert specific["permissionDecision"] == "allow"
        updated = specific["updatedInput"]
        assert updated["message"].startswith(REPORT_FLAG_HEADING)
        assert "src/loader.py:40" in updated["message"].split("\n\n", 1)[0]
        assert updated["message"].endswith(self.REPORT)
        assert updated["note"] == "kept", "updatedInput replaces the whole input"
        assert "src/loader.py:40" in specific["additionalContext"]

    def test_a_report_whose_citations_exist_is_not_touched(self) -> None:
        assert self.handback("I found the loader in `real.py:2`.") is None

    def test_the_report_denied_before_is_the_draft_the_next_call_answers(self) -> None:
        draft = "The count is 12 [?]."
        session = self.root / "session.jsonl"
        self.transcript(
            user_text("count them"),
            handback_call(draft, "u-report"),
            name="session/subagents/agent-one.jsonl",
        )
        extra = {"transcript_path": str(session)}
        first = required(self.handback(draft, **extra))
        assert first["hookSpecificOutput"]["permissionDecision"] == "deny"
        second = required(self.handback("The count is 12.", **extra))
        reason = second["hookSpecificOutput"]["permissionDecisionReason"]
        assert UNMARKED_HEADING in reason


class EveryPassIsBoundedByAHookTimeout(unittest.TestCase):
    def test_the_stop_subagent_stop_and_handback_hooks_carry_a_timeout(self) -> None:
        hooks = json.loads((PLUGIN_ROOT / "hooks" / "hooks.json").read_text())["hooks"]
        for event in ("Stop", "SubagentStop", "PreToolUse"):
            for group in hooks[event]:
                for hook in group["hooks"]:
                    with self.subTest(event=event):
                        assert isinstance(hook.get("timeout"), int)
                        assert 0 < hook["timeout"] <= 30


if __name__ == "__main__":
    unittest.main()
