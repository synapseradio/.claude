#!/usr/bin/env python3
"""The verification pass for epistemic marks, run from four hook events.

Bare from Stop, blocking on a pass that finds a line still owed an act, up to
BLOCK_CAP blocks in a turn.
With --delegate from SubagentStop, where a relaying mark is left standing for
the delegate's own report to carry, since nothing this hook returns reaches
the caller. With --handback from PreToolUse on SubagentHandback, which reads
the report a subagent in auto mode delivers through that tool and denies it
in place of a SubagentStop block. With --batch from PostToolBatch, which
never blocks and reports a line once per session.

Every pass reads for marks and for citations, and stays silent only about
lines the model was already sent. Three checks on citations join the
findings of every pass, under the same block cap. A source-mark line a block
sent back may not return with its mark gone and no source beside it
(check 1, shadowed until CHECK_ONE_BLOCKS is set). A `path:line` citation
must name a file holding the line (check 2). A URL citation must answer from
a public host with anything but 404 or 410 (check 3).

Once a turn holds BLOCK_CAP blocks, a Stop, SubagentStop or handback pass
that would block returns the same findings as `additionalContext` and never
blocks again that turn, which keeps the hook under the harness's override
after eight consecutive continuations. Without a writable state directory
the cap is one block: the first pass blocks, and any pass the harness reports
as continued carries its findings as context. A handback pass cannot tell a
retry from a first call without that record, so it never denies there.
"""

import json
import os
import sys
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from epistemic_marks import urls
from epistemic_marks.answers import unanswered
from epistemic_marks.citations import BadRange, PathCitation, UrlCitation, extract
from epistemic_marks.ledger import (
    UrlCache,
    append_shadow,
    fingerprint,
    forget_turn,
    prepare,
    prune,
    read_reported,
    read_turn,
    read_url_cache,
    shadow_path,
    state_dir,
    state_key,
    state_path,
    unrecorded,
    url_cache_path,
    write_reported,
    write_turn,
    write_url_cache,
)
from epistemic_marks.marks import RELAY_MARKS, SOURCE_MARKS
from epistemic_marks.messages import (
    DeadCitation,
    DeadReason,
    Mode,
    build_context,
    build_findings,
    build_report_flag,
)
from epistemic_marks.output import allow_with_input, block, context, deny
from epistemic_marks.paths import PathOutcome, check_paths, roots_from
from epistemic_marks.routes import denied_routes
from epistemic_marks.scan import (
    batch_transcript,
    claim_text,
    last_turn_entries,
    last_turn_text,
    marked_lines,
    prose_lines,
    text_blocks,
    turn_drafts,
)

# The most blocks one turn draws from this hook. The harness overrides the
# next block after eight consecutive continuations, per
# https://code.claude.com/docs/en/hooks, so the hook stops blocking well short.
# A handback denial counts as a block, and Claude Code ends a subagent whose
# report is denied a fourth time with no report delivered, per
# https://code.claude.com/docs/en/hooks, so the cap also keeps every report
# within that limit.
BLOCK_CAP = 2

# Without a state directory no count survives a pass. The first pass blocks,
# and a pass arriving with stop_hook_active set counts as following that block.
UNRECORDED_CAP = 1

# Whether check 1 blocks. While it is False the check runs and logs each line
# it would block to the session's shadow log, and blocks nothing.
CHECK_ONE_BLOCKS = False


def emit(output) -> None:
    """Print one hook output and end the pass."""
    json.dump(output, sys.stdout)
    sys.exit(0)


def flat(*groups) -> list[str]:
    """Every line of every group, in order."""
    return [line for group in groups for lines in group.values() for line in lines]


def opens_on(reply, standing_lines, marked) -> bool:
    """Whether the reply puts every line in `standing_lines` ahead of every line with no mark.

    `marked` holds every line the scan found carrying a mark, any of which
    may sit in the opening. Blank lines, headings and labels ending in a
    colon are passed over.
    """
    wanted = set(standing_lines)
    for raw in reply.splitlines():
        if not wanted:
            break
        line = claim_text(raw)
        if not line or line.startswith("#") or line.rstrip("*_ ").endswith(":"):
            continue
        if line not in marked:
            return False
        wanted.discard(line)
    return not wanted


@dataclass(frozen=True)
class Turn:
    """What a turn's record holds when a pass opens it."""

    directory: Path
    path: Path
    recordable: bool
    again: bool
    sent: frozenset[str]
    issued: int
    cap: int

    @property
    def capped(self) -> bool:
        return self.issued >= self.cap


@dataclass(frozen=True)
class Findings:
    """What a pass owes the model, split by the act each part asks."""

    fresh: dict[str, list[str]]
    mentions: dict[str, list[str]]
    relay: dict[str, list[str]]
    standing: dict[str, list[str]]
    routes: list[str]
    unmarked: dict[str, list[str]] = field(default_factory=dict)
    dead: tuple[DeadCitation, ...] = ()
    # What check 1 would have blocked while it is shadowed, as shadow log records.
    shadowed: tuple[dict, ...] = ()
    # The URL cache after this pass, where it gained an answer.
    cache: UrlCache | None = None

    @property
    def owed(self) -> bool:
        return bool(self.fresh or self.standing or self.routes or self.unmarked or self.dead)

    @property
    def newly(self) -> list[str]:
        return flat(self.fresh, self.mentions, self.relay)


def open_turn(payload, again) -> Turn:
    """Read the turn's record, which holds every line a pass sent the model and the blocks drawn.

    The record starts a turn over at its first pass, which the harness
    marks by leaving stop_hook_active unset: that field is set only while
    it is "already continuing as a result of a stop hook", per
    https://code.claude.com/docs/en/hooks. It says some hook continued the
    turn, not that this one sent the model every line, so a line first
    written after a block, or in a turn another plugin's Stop hook
    continued, still goes out. Where no record can be kept, no line counts
    as sent, so every pass sends every line, and UNRECORDED_CAP sets the
    block count. A first pass has no record to read and draws no block yet,
    so only a later pass asks whether the directory can be written.

    `again` is None for a pass the harness gives no such field, a handback:
    the pass is a later one where a record of the turn exists, and where
    none can be kept it counts as one past the cap.
    """
    directory = state_dir()
    path = state_path(directory, f"{state_key(payload)}-stop-sent")
    recordable = False
    recorded, issued, cap = [], 0, BLOCK_CAP
    if again is not False:
        recordable = prepare(directory)
        if recordable:
            recorded, issued = read_turn(path)
        else:
            issued, cap = 1, UNRECORDED_CAP
    if again is None:
        again = bool(recorded or issued) or not recordable
    return Turn(directory, path, recordable, again, frozenset(recorded), issued, cap)


def assess(turn, reply, lines_by_mark, mentions, carried, routes) -> Findings:
    """What `reply` still owes after the lines the turn already sent."""
    fresh = unrecorded(lines_by_mark, turn.sent)
    # A marked line already sent back for its check may stand, since the
    # check it waits on can be out of reach, but only at the head of the
    # reply, where the rule text tells the writer to put it. So the loop ends
    # when the reply does what the block asked; the harness's own end is its
    # override after eight consecutive continuations, per
    # https://code.claude.com/docs/en/hooks
    standing = {}
    if turn.again:
        listed = {
            mark: kept
            for mark, lines in lines_by_mark.items()
            if (kept := [line for line in lines if line not in fresh.get(mark, [])])
        }
        marked = set(flat(lines_by_mark, carried))
        if not opens_on(reply, flat(listed), marked):
            standing = listed
    return Findings(
        fresh,
        unrecorded(mentions, turn.sent),
        unrecorded(carried, turn.sent),
        standing,
        routes,
    )


def record(turn, found) -> bool:
    """Write the turn's record after a pass, reporting whether it holds the pass's blocks."""
    if found.newly or found.owed:
        if turn.recordable or prepare(turn.directory):
            return write_turn(
                turn.path,
                sorted(turn.sent | {fingerprint(line) for line in found.newly}),
                turn.issued + int(found.owed and not turn.capped),
            )
        return False
    if not turn.again:
        forget_turn(turn.path)
    return True


def recover_sent(drafts, sent, own) -> tuple[dict[str, list[str]], list[str]]:
    """The source-mark lines a block sent back, with their text, and the transcript entries that held them.

    A line counts where a draft of the turn holds it under a source mark, the
    turn record lists its fingerprint, and the final text's own marked lines
    lack it. A draft the transcript has not yet recorded recovers nothing,
    and its lines pass.
    """
    recovered: dict[str, list[str]] = {}
    origins: list[str] = []
    for draft in drafts:
        lines, _ = marked_lines([draft.text])
        for mark in SOURCE_MARKS:
            for line in lines.get(mark, []):
                kept = recovered.setdefault(mark, [])
                if fingerprint(line) in sent and line not in own.get(mark, []) and line not in kept:
                    kept.append(line)
                    if draft.entry and draft.entry not in origins:
                        origins.append(draft.entry)
    return {mark: lines for mark, lines in recovered.items() if lines}, origins


def dead_citations(
    reply, payload, cache, *, opener=None
) -> tuple[list[DeadCitation], UrlCache | None]:
    """The citations in `reply` that name no source, and the URL cache where this pass added to it.

    The URL threads start before the path checks, so local work overlaps the
    network wait. The join is bounded, so a pass whose URL phase fails to
    return reports no URL findings and goes on.
    """
    cites = list(dict.fromkeys(extract(reply)))
    cited_paths = [cite for cite in cites if isinstance(cite, PathCitation)]
    cited_urls = [cite for cite in cites if isinstance(cite, UrlCitation)]
    box: dict[str, urls.UrlChecks] = {}

    def fetch() -> None:
        box["checks"] = urls.check_urls(cited_urls, cache, payload.get("prompt_id"), opener=opener)

    fetching = threading.Thread(target=fetch, daemon=True)
    if cited_urls:
        fetching.start()
    on_disk = check_paths(cited_paths, roots_from(payload, os.environ)) if cited_paths else {}
    if cited_urls:
        fetching.join(urls.DEADLINE + 2)
    checks = box.get("checks")

    dead = []
    for cite in cites:
        if isinstance(cite, BadRange):
            dead.append(DeadCitation(cite.token, DeadReason.BAD_RANGE, ""))
        elif isinstance(cite, PathCitation):
            outcome, detail = on_disk[cite]
            reason = {
                PathOutcome.NOT_FOUND: DeadReason.NO_FILE,
                PathOutcome.NOT_A_FILE: DeadReason.NOT_A_FILE,
                PathOutcome.SHORT: DeadReason.SHORT,
            }.get(outcome)
            if reason:
                dead.append(DeadCitation(cite.token, reason, detail))
        elif isinstance(cite, UrlCitation) and checks:
            result = checks.results[cite.url]
            if result.outcome is urls.UrlOutcome.MISSING:
                dead.append(
                    DeadCitation(cite.token, DeadReason.PAGE_MISSING, f"answers {result.status}")
                )
            elif result.outcome is urls.UrlOutcome.UNREACHABLE:
                dead.append(DeadCitation(cite.token, DeadReason.UNREACHABLE, ""))
    return dead, checks.cache if checks and checks.cache != cache else None


def findings_for(
    reply,
    payload,
    turn,
    *,
    delegate,
    texts=None,
    entries=(),
    routes=(),
    transcript="",
    opener=None,
) -> Findings:
    """Everything a pass owes the model for its final text: marks, routes, and the three citation checks.

    `texts` holds every message the marks are read from, the final text alone
    where it is omitted. `entries` holds the turn's transcript entries, which
    check 1 reads the blocked draft from on a later pass. Stop, SubagentStop
    and the handback pass all call this, so one cap governs every check.
    """
    lines_by_mark, mentions = marked_lines(texts if texts is not None else [reply])
    carried = split_relay(lines_by_mark, delegate)
    found = assess(turn, reply, lines_by_mark, mentions, carried, list(routes))

    unmarked, shadowed = {}, ()
    if turn.again:
        sent, origins = recover_sent(turn_drafts(entries), turn.sent, lines_by_mark)
        bare = unanswered(sent, prose_lines(reply))
        if CHECK_ONE_BLOCKS:
            unmarked = bare
        else:
            shadowed = tuple(
                {
                    "fingerprint": fingerprint(line),
                    "mark": mark,
                    "transcript": transcript,
                    "entries": origins,
                }
                for mark, lines in bare.items()
                for line in lines
            )

    cache = read_url_cache(url_cache_path(turn.directory, payload.get("session_id") or "session"))
    dead, updated = dead_citations(reply, payload, cache, opener=opener)
    return replace(found, unmarked=unmarked, dead=tuple(dead), shadowed=shadowed, cache=updated)


def persist(turn, payload, found) -> None:
    """Write what a pass learned beyond the turn record: the URL cache and the shadow log."""
    if not (found.cache is not None or found.shadowed):
        return
    if not prepare(turn.directory):
        return
    if found.cache is not None:
        write_url_cache(
            url_cache_path(turn.directory, payload.get("session_id") or "session"), found.cache
        )
    append_shadow(shadow_path(turn.directory, state_key(payload)), found.shadowed)


def message_for(mode, found, delegate) -> str:
    return build_findings(
        mode,
        found.fresh,
        found.relay,
        delegate,
        found.standing,
        found.mentions,
        found.routes,
        found.unmarked,
        found.dead,
    )


def split_relay(lines_by_mark, delegate) -> dict[str, list[str]]:
    """The marks a delegate carries upward, taken out of `lines_by_mark`, as a second group."""
    if not delegate:
        return {}
    return {token: lines_by_mark.pop(token) for token in RELAY_MARKS if token in lines_by_mark}


def run_stop(payload, delegate) -> None:
    # The harness flushes the turn's assistant entries after Stop hooks run,
    # so last_assistant_message carries the final reply and the transcript
    # supplies the earlier messages of the same turn.
    reply = payload.get("last_assistant_message") or ""
    texts = [reply]
    # agent_transcript_path names the calling subagent's own transcript;
    # transcript_path names the session-level file every concurrent subagent
    # and the orchestrator write to.
    transcript = payload.get("agent_transcript_path") or payload.get("transcript_path", "")
    again = bool(payload.get("stop_hook_active"))
    # A later pass judges the reply rewritten after the block. The earlier
    # messages of the turn hold the superseded draft, whose lines the rewrite
    # already answered, so only the rewrite is read.
    entries = last_turn_entries(transcript) if transcript and Path(transcript).exists() else []
    if not again:
        drafted = [
            text
            for entry in entries
            if entry.get("type") == "assistant"
            for text in text_blocks(entry.get("message", {}))
        ]
        texts = drafted + texts
    # A fetch a permission check denied, where a mark followed with no other
    # route tried, blocks on every pass while it holds: trying a second route
    # is the one act that ends it, and the turn's block cap bounds the rest.
    routes = denied_routes(entries, reply, drafts=not again)

    turn = open_turn(payload, again)
    found = findings_for(
        reply,
        payload,
        turn,
        delegate=delegate,
        texts=texts,
        entries=entries,
        routes=routes,
        transcript=transcript,
    )
    record(turn, found)
    persist(turn, payload, found)

    event = "SubagentStop" if delegate else "Stop"
    if found.owed:
        mode = Mode.CAPPED if turn.capped else Mode.BLOCK
        message = message_for(mode, found, delegate)
        emit(context(event, message) if turn.capped else block(message))
    # A mention claims nothing and a relayed line is the caller's to settle,
    # so neither blocks. additionalContext still hands each one to the model
    # and continues it, the one way a Stop or SubagentStop hook has to do
    # that without a block, per https://code.claude.com/docs/en/hooks. The
    # record keeps a line it carried from going out twice.
    if found.mentions or found.relay:
        notice = build_findings(Mode.NOTICE, {}, found.relay, delegate, mentions=found.mentions)
        emit(context(event, notice))
    sys.exit(0)


def run_handback(payload) -> None:
    """Check the report a subagent delivers through SubagentHandback, before it is delivered.

    A PreToolUse hook matched on SubagentHandback receives the report as
    `tool_input.message`, and a `deny` makes Claude Code tell the subagent
    up to three times that its report was not delivered, after which the
    subagent ends with no report, per
    https://code.claude.com/docs/en/hooks. A deny therefore counts against
    the turn's block cap like a SubagentStop block, and a pass at the cap, or
    one that cannot record its denial, allows the handback with its findings
    as context, so a report is delivered on the third try at the latest.
    Where citation findings still stand at that point, the allowed report
    also opens on them, through `updatedInput`.
    """
    tool_input = payload.get("tool_input")
    message = tool_input.get("message") if isinstance(tool_input, dict) else None
    if not isinstance(message, str):
        sys.exit(0)
    turn = open_turn(payload, None)
    transcript = batch_transcript(payload)
    entries = (
        last_turn_entries(transcript)
        if turn.again and transcript and Path(transcript).exists()
        else []
    )
    found = findings_for(
        message, payload, turn, delegate=True, entries=entries, transcript=transcript
    )
    counted = record(turn, found)
    persist(turn, payload, found)

    event = "PreToolUse"
    if found.owed:
        denying = not turn.capped and counted
        text = message_for(Mode.BLOCK if denying else Mode.CAPPED, found, True)
        if denying:
            emit(deny(text))
        if found.dead or found.unmarked:
            # The report goes through, so its reader gets the findings with
            # it. Whether updatedInput takes effect on SubagentHandback is
            # unconfirmed, so the findings also ride as context, per
            # https://code.claude.com/docs/en/hooks
            flag = build_report_flag(found.dead, found.unmarked)
            emit(allow_with_input({**tool_input, "message": f"{flag}\n\n{message}"}, text))
        emit(context(event, text))
    if found.mentions or found.relay:
        emit(
            context(
                event,
                build_findings(Mode.NOTICE, {}, found.relay, True, mentions=found.mentions),
            )
        )
    sys.exit(0)


def run_batch(payload) -> None:
    transcript = batch_transcript(payload)
    if not transcript or not Path(transcript).exists():
        sys.exit(0)
    lines_by_mark, _ = marked_lines(last_turn_text(transcript))
    directory = state_dir()
    if not prepare(directory):
        sys.exit(0)
    prune(directory, time.time())
    path = state_path(directory, state_key(payload))
    reported = read_reported(path)
    seen = set(reported)
    fresh = unrecorded(lines_by_mark, seen)
    if not fresh:
        sys.exit(0)
    for line in flat(fresh):
        fp = fingerprint(line)
        if fp not in seen:
            seen.add(fp)
            reported.append(fp)
    write_reported(path, reported)
    emit(context("PostToolBatch", build_context(fresh, delegate=bool(payload.get("agent_id")))))


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        sys.exit(0)
    args = sys.argv[1:]
    if "--batch" in args:
        run_batch(payload)
    if "--handback" in args:
        run_handback(payload)
    run_stop(payload, delegate="--delegate" in args)


if __name__ == "__main__":
    main()
