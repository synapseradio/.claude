# Where the mark vocabulary lives

This note records the decisions about ownership: which artifact owns the list
of epistemic marks, which owns what a mark means, which owns what to do about
one, and what this plugin is allowed to reach for. Read it before changing a
mark, adding one, or removing one.

## The problem

An epistemic mark is a short token written at the end of a clause to say the
claim in that clause is not yet known. `[?]` says no source is on file. Two
artifacts have to agree about which tokens exist:

- Hooks scan finished text for marks and block the reply until each one
  resolves. They recognize marks.
- Rule text delivered into the session tells a model which mark to write and
  what each one obliges. It teaches marks.

This plugin ships both. The hooks recognize marks, `rule-text/epistemic-marks.md`
teaches them, and `hooks/deliver-rule.py` delivers that file at session start
and at subagent start. The two stay separate files, so they can drift apart.
Two failures follow, and both are quiet. A mark the rule text teaches and the
hooks do not check lets every claim under it leave the session unverified. A
mark the hooks block and no rule text mentions corrects a model against
something nothing taught it.

Someone could falsify the problem by finding a check that fails when one side
gains or loses a mark: a shared import, a generator, a test, a lint rule.

## Options

**Stand still.** Both sides keep stating the vocabulary independently. This
costs nothing on the day the tokens agree. It leaves both quiet failures in
place.

**Make the rule text the source and have the hooks read it.** The vocabulary
would be stated once, in the artifact a model actually reads. A hook receives
no rule text, so it would have to open the shipped file and parse prose
written for a model. That prose gives each mark's meaning and carries neither
a label nor an act, so the hooks would still need a second statement of both,
and a rewording of the prose would change what they enforce.

**Make the plugin the source and have the rule text cite it.** The vocabulary
would be stated once, in a data file the hooks load and the rule text points
at. Rule text reaches a model as words in a context window, with nothing to
follow and no file to open, so a citation there would leave the model unable
to learn what the marks are.

**Make the plugin the source, let the rule text restate, and bind the two
with a test.** The plugin holds one machine-readable statement of the
vocabulary. Rule text goes on teaching the marks in prose, because its reader
needs the meaning on the page. A test reads that text and fails when its mark
set diverges from the plugin's.

## The choice

The fourth option holds. `epistemic_marks/marks.py` carries the vocabulary as
a tuple of records, each with a token, a label, a name, and the two acts that
close the mark. Every other module reads that tuple and writes no mark as a
literal. The message builders branch on nothing: they look each detected
mark's act up on its own record, so a reply carrying one mark reads one
instruction.

The rule asks a writer who refers to a mark to name it in words rather than
write the token, so each record's `name` serves one reader: `scan.py` exempts
a line from the scan where it calls a mark by its name beside the glyph, which
is how a reply can document the vocabulary without blocking on itself. No
message prints a name.

The hooks enforce the vocabulary, which settles the ownership question: the
plugin owns it. The rule text ships beside it as prose, and
`hooks/deliver-rule.py` delivers it, so the enforced vocabulary is readable
and checkable from here without reaching into anything outside the plugin.

`tests/test_delivery.py` (`test_the_shipped_rule_text_and_the_hooks_name_the_same_four_marks`, line 58) binds the sides. Both artifacts ship in this
directory, so the comparison needs no path from anyone and takes no setting:
it reads `rule-text/epistemic-marks.md`, scans it for anything mark-shaped,
and compares that set against the tuple. A disagreement is this plugin's own
defect, which is why nothing about the check is optional.

**What it buys.** Divergence turns into a red test naming the token. One edit
changes a mark's name, its label and both its acts together. Adding a mark to
the rule text without adding it here fails a check, and so does the reverse.
The check runs identically for everyone, since there is no configuration for
an installation to get wrong or leave unset.

**What it sacrifices.** The duplication survives. Two artifacts still state
four tokens, and whoever changes one still has to change the other. The test
only reports the mismatch; it repairs nothing. Matching token sets are nearly
all it compares: it also pins each mark's name, which `scan.py` needs a
writer to be able to use, and nothing else about the wording.

## The division of labour

The rule owns meaning. The plugin owns the act. A gloss says what a mark
means; an instruction says what to do about one. A sentence stating a mark's
meaning in both places is a defect, because the two are then free to move
apart and only one of them reaches a reader who can act.

The rule keeps what each mark means, how to sort a claim and cite it,
holding a step until its mark resolves, trying every route before a mark is
written, and every act on a mark that arrives in a delegate's report or a
prompt, since no pass reads those. The messages own the act on a mark a
check found in the agent's own text. No instruction sits in both.

A record therefore carries no gloss. It carries a per-mark instruction in two
forms: `resolve` for the case where this pass can settle the mark, `carry` for
the case where it cannot and the mark travels in the report instead. A block
message holds one act per mark, emitted only for a mark the pass actually
found.

Every group an agent reads carries its act, including the notice's groups:
a surviving mark is listed under its carry act, and a mention under the
check its writer owes. A bare list reports the state and leaves the agent
with nothing to do about it. Each output states what it found, then what to
do now, in plain terms rather than as an out-of-band command, since the
harness warns that `additionalContext` framed that way can read as an
injection. Every output reaches the model, and every output but the rule
delivery carries the same text as a `systemMessage` that shows it to the user
too, so no output informs the user alone and every group, a second pass's
included, states the act for the agent.

One constraint governs every generated string. The output is read by an agent
on a machine whose toolset this plugin cannot know, so no generated line names
a tool, and every line phrases the act to perform rather than the call to
make.

## Marks and citations

The plugin checks mark tokens, and whether a cited source exists. Nothing
else. `epistemic_marks/scan.py` finds each mark and each line that names a
mark in words, and every hook pass acts on what it finds. The rule text
governs a claim that carries no mark. Detecting a claim by word presence
would deny sound text and pass a flat claim with no source, because whether a
claim rests on evidence is a fact about the writer's session, and the page
does not show it. The citation checks below read the tokens a reply cites as
sources, which the page does show.

### Where each case is held

**The rule text sorts by evidence, never by wording.** A claim is sorted by
where its support sits: seen this session, arrived with a citation, stated by
the user, arrived without a source, a decision for someone else, and
otherwise the unsourced mark. The last arm is the default, so a claim takes
the mark because the writer saw no evidence for it, whether or not a word of
doubt is on it. Only the writer knows what they saw, which is why this layer
alone holds a claim stated flat. The rule text also says that wording is no
mark, that a sentence resting on a marked claim takes the mark, and that a
step resting on a marked claim waits for the check.

**The hooks hold what a token makes visible.** The Stop and SubagentStop
passes block on a mark, a PreToolUse pass on `SubagentHandback` denies a
subagent's handed-back report that carries one, and the PostToolBatch pass hands a mark back
mid-turn with its act. Inside a delegate (the payload carries an `agent_id`)
that pass gives a relaying mark its carry act, as SubagentStop does, since a
delegate reaches its caller only through its report. No pass reads a
delegate's prompt. A marked claim in a prompt is how the rule asks an
unchecked observation to travel, and an unmarked one is the rule text's: it
reaches every delegate as it starts, and its secondhand arm names the prompt
that spawned the delegate.

**No hook calls a model.** A prompt-type hook on Stop would read every reply
with a second model call, which doubles what a session spends.
`test_every_hook_is_a_local_command_and_no_hook_calls_a_model` in
`tests/test_delivery.py` pins it.

### Decisions

**A line naming a mark in words is a mention.** It is not a claim under the
mark, and the Stop pass lists it in a notice so the exemption stays visible.
A glyph in quotes of its own, or straight after its own name, on a line that
names the mark, reads as pointing at the mark.

**A mark in code formatting is never a claim.** Every inline code span is
blanked from the prose a claim can sit in, whatever it holds. A span follows
the CommonMark rule: a run of backticks closes at the next run of the same
length on the line (<https://spec.commonmark.org/0.31.2/#code-spans>), so a
double-backtick span can hold a single-backtick mark. A span holding a mark
alone makes its line a mention of that mark, listed in the notice the way a
named mark is, and never blocks.

**A mark blocks until the reply opens on it.** A mark may stand after its
pass, because the check it waits on can be out of reach, and the block
message tells the writer to open the reply on it. The loop ends when the reply does
that or resolves the mark. The only other end is the harness's own: after
eight consecutive continuations it overrides the next block and ends the turn
(<https://code.claude.com/docs/en/hooks>). No hook output prevents that
override, so a block cannot be the only way a finding reaches the model.
`BLOCK_CAP = 2` in `hooks/verify-marks.py` is the most blocks one turn draws,
well short of the override. Once a turn holds that many, a Stop,
SubagentStop or handback pass that would block returns the same findings as
`additionalContext`, with a `systemMessage` mirror, and never blocks again
that turn. Where no state directory can be written, no count survives a pass,
so the cap is one block: the first pass blocks, and any pass the harness
reports as continued sends its findings as context.

**A quotation holds no claim.** A block-quoted line and quoted text are
skipped by the mark scan, since the rule text keeps both forms for words
someone else wrote. Quotes around a mark alone still leave
it a claim. A double-quoted run is followed across the
wrapped lines of one paragraph, up to 600 characters and never past a blank
line; a single quote pairs within its line, because it also writes an
apostrophe.

## What a handback pass checks

From Claude Code v2.1.271, a subagent in auto mode delivers its report
through a `SubagentHandback` tool call, and the report is the call's
`tool_input.message`. `last_assistant_message` at SubagentStop then holds
only the subagent's closing text
(<https://code.claude.com/docs/en/hooks>). `hooks/hooks.json` matches
`verify-marks.py --handback` as a PreToolUse hook on `SubagentHandback`, and
the pass runs the delegate check of the SubagentStop pass on that message
alone, with the same record and the same cap.

- A finding that blocks at SubagentStop is a `permissionDecision: "deny"`
  here, with the SubagentStop block's message as the reason. Claude Code
  tells the subagent its report was not delivered and to call the tool
  again, up to three times, after which the subagent ends with no report.
- A relaying mark does not deny. Its line travels as `additionalContext`
  on the PreToolUse output, as it does at SubagentStop.
- A deny counts as a block in the turn's record, keyed by the subagent's
  `agent_id`. At the cap the pass allows the handback and carries the
  findings as context, so a report is delivered on the third call at the
  latest. The cap of two keeps every report inside the limit of three.
- Without a state directory that can be written, a handback pass cannot count
  its denials, so it never denies. It allows the report and carries the
  findings as context.
- The pass checks no denied fetch, since the report is the whole text it
  judges. On a later pass it reads the subagent's transcript for the report
  the previous call sent (check 1 below), which `turn_drafts` takes from the
  `message` of each earlier `SubagentHandback` call.
- A report allowed at the cap with a citation finding still standing opens on
  that finding: the pass returns `permissionDecision: "allow"` with
  `updatedInput` holding the whole input and `message` led by the finding, so
  the report's reader receives it flagged. Whether `updatedInput` takes effect
  on `SubagentHandback` is not stated in
  <https://code.claude.com/docs/en/hooks>, so the same findings also ride as
  `additionalContext`.

## What the citation checks read

Three checks join the findings of the Stop, SubagentStop and handback
passes. `findings_for` in `hooks/verify-marks.py` computes them with the mark
findings, so all three passes share one message and one block cap. They check
that a cited source exists. They do not check that the writer read it, or
that it backs the claim. Whether a sentence carries weight, and whether a
delegate owed citations at all, stay judgments the rule text carries.

1. **A source line keeps a source or its mark.** A line a block sent back for
   a source mark may not return with the mark gone and no source beside it.
2. **A path citation names a file holding the line.**
3. **A URL citation answers from a public host with anything but 404 or 410.**

Every pass reads its final text from `last_assistant_message`, or from
`tool_input.message` on handback, since the transcript may lag the in-memory
conversation (<https://code.claude.com/docs/en/hooks>). Checks 2 and 3 run on
every pass, the first included, so a first block carries every finding in one
message and the two-block budget is spent once. Citation findings are never
recorded as sent: a dead citation stays owed while it stands, as a denied
route does, and the cap ends the loop.

### Check 1

A later pass recovers the blocked draft from the transcript, since the record
holds fingerprints and no text. It keeps each draft line under a source mark
whose fingerprint the record lists and which the final text no longer marks.
`epistemic_marks/answers.py` then finds each line's answer in the final text:
the reply line holding at least half of the line's word bigrams, after marks,
citation tokens, code ticks and emphasis are removed. Containment keeps a
claim the writer hedged or folded into a longer line, where a symmetric ratio
drops it. An answer with no mark and no citation is bare.

- A line no reply line reaches half of counts as cut and passes, since the
  mark's own act tells the writer to remove a claim the evidence contradicts.
- A draft the transcript has not yet recorded recovers nothing, and its lines
  pass.
- A claim reworded below half its bigrams passes.

Check 1 blocks. Each bare line joins the findings as a block group under the
same block cap as the other checks.

### Extraction

`epistemic_marks/citations.py` is the grammar. A code span counts only where
it holds one citation and nothing else, because nearly every path a reply
cites sits in a code span; the span is then blanked, so a path inside a longer
span, such as a grep command, is no citation. Fenced lines, block-quoted
lines and quotations are skipped. A path needs a `/` or a dot after its first
character and is not a bare number, so times, addresses and `localhost:3000`
are no citation. A line is `:N`, `:N-M`, `:N:C` or `#LN`, and a line 0 or a
range ending before it starts is a `BadRange`. A line with no path before it
cites the file the reply names most recently before it, in a code span or in
prose, on the same line or an earlier one. That file counts where it was named
with a line, or without one but with a directory: a bare name such as
`helpers.js` or `Node.js` is as often a library or a file elsewhere, so it
leaves the earlier file in place. The line becomes a `PathCitation` of that
file, so check 2 reads the line from it. With no such file earlier in the reply it is no citation,
and a time or a ratio such as `12:30` is none, since a bare line does not
follow a word character. Because that file can sit on an earlier line,
`cited_lines` reads the whole reply and hands check 1 the lines that hold a
citation. A URL keeps its balanced
parentheses, loses trailing punctuation and its fragment, and is no citation
under a reserved example host (RFC 2606, RFC 6761). A span holding a program
that `shutil.which` finds, with arguments, is a command, which satisfies check
1 and is checked no further.

A host and port written bare, such as `example.com:443`, reads as a path, and
so does an example path with a line; the block's act tells the writer to move
either into a fenced block.

### Check 2

`epistemic_marks/paths.py` expands `~` and `$HOME/` under the inherited
`HOME`, takes an absolute path as written, and tries a relative path under
each base in order: `cwd`, the repository above it, `CLAUDE_PROJECT_DIR`, and
the repository above that. A path missing under every base is looked up by
suffix in `git ls-files` of each repository, run once per pass under a
2-second limit. A file counts as holding the line when it has that many lines,
a last line without a newline included; a file read past 64 MiB counts as
holding it, and a file the hook may not read passes.

A path the pass cannot locate blocks, and the act asks for a path from the
repository root or in full: a reader cannot open what the hook cannot find.
It lets through a relative path that exists under a base while the claim
concerned another, and a line that exists but does not back the claim.

### Check 3

`epistemic_marks/urls.py` sends HEAD, and retries as a one-byte GET on 403,
404, 405 and 501, with no cookies, credentials or body.

| Answer | Outcome |
| --- | --- |
| 404, 410 | missing, blocks |
| no answer: DNS, connect, TLS or timeout | unreachable, blocks |
| 401, 403, 407, 429, 451 | walled, passes |
| any other status, 5xx included | exists, passes |
| non-public address, past the per-pass cap, past the deadline | skipped, passes |

An unreachable URL blocks because no source the hook cannot reach could have
been confirmed by the writer either. A wall passes, since real pages answer
403 to a client that is no browser. A host that answers 200 for a missing page
passes.

A hook's request bypasses the permission system, and a cited URL can come from
text a fetched page planted. So every hop, the first and each redirect,
resolves its host and connects only to an address `ipaddress` calls global and
not multicast, and the connection goes to the address checked, not to a second
lookup. Intranet pages go unchecked and pass.

A pass runs one 4-second deadline over the URL phase, on at most 8 threads and
20 uncached URLs; URLs beyond that are skipped. Lookups run in daemon threads
joined against the deadline, since a DNS lookup ignores the socket timeout,
and the process exits without joining them. A thread pool would join its
workers at exit. The Stop, SubagentStop and handback hook entries carry a
`timeout` of 30 seconds, so a stuck pass cannot hold a turn for the default
600.

Answers are cached in `<session id>-urls.json`, keyed by the hash of the URL so
the file holds no URL text. A page found or walled holds for the session. A
missing or unreachable page holds only for the prompt that found it, so a fix
or a recovered network shows on the next prompt.

## A denied fetch

A permission check that denies a fetch closes one route to a source, and the
source stays where it was. The rule text sends the writer down every other
route in reach before a mark may stand in the source's place, and has the
caller resolve such a mark rather than relay it.

No hook can list every route a machine offers, so `epistemic_marks/routes.py`
holds the floor the transcript can show. The Stop and SubagentStop passes
block when the turn's last fetch was denied on its first try, a source mark
follows it, and no other fetch came after the denial. A fetch is a tool whose
name says fetch, extract, scrape, crawl or browse, or a shell command that
runs curl, wget or tvly or names a URL. A denial is the tool-result text the
auto mode classifier or a permission rule writes.

**It blocks on every pass while it holds.** A block that fired once would
let a reply that reopened on the same mark pass the second time. Trying a second route is the one act that ends it,
and the turn's block cap bounds the rest.

**A second try ends it, whatever its result.** Past the second route the
duty to try every route, and to name each one tried, sits in the rule text. A
hook that kept blocking until some fetch succeeded would block a turn whose
every route is truly closed until the cap ran out.

**A person's refusal never matches.** A refused tool call writes "The user
doesn't want to proceed with this tool use" to the transcript, which the
denial pattern leaves alone, so no block sends the writer around a person's
no.

## What a SubagentStop hook can hand back

Nothing a `SubagentStop` hook returns reaches the parent session. The hook
addresses the delegate; the delegate's own report is what carries an item to
the caller. Injecting context into the caller after a delegate returns would
need a `PostToolUse` hook on the `Agent` tool, which this plugin does not use.

The delegate's relay listing travels as `hookSpecificOutput.additionalContext`
with `hookEventName` set to `"SubagentStop"`, not as a block, since a block
would stall a delegate on a question it cannot answer. Like every output, it
also carries the same text as a `systemMessage`, which shows it to the user
and reaches no one else.

`additionalContext` continues the subagent, and it travels the same loop
protections a block does: the `stop_hook_active` input and the harness's cap
of eight consecutive continuations, per
<https://code.claude.com/docs/en/hooks>. Re-sending the listing every pass is
a loop, wasteful for all eight, so a record decides what a later pass sends.

`verify-marks.py` keeps that record per turn, in a file of its own beside the
batch record: a fingerprint of every line it sent the model since the turn's
first pass. A later pass sends each line once. A line already in the record
returns nothing, and a line first written after a block, or in a turn another
plugin's Stop hook continued, still goes out, since `stop_hook_active` says
only that some hook continued the turn. Where no record can be kept, every
pass sends every line until the harness's cap ends the turn. Silence matters
here beyond cost, since each restart writes a new last message, and the last
message is the report the caller receives.

What a later pass blocks on follows from the same record. A mark already sent
back for its check may stand, if the reply opens on it, as the block
message asks. The check wants every line still marked ahead of every line
that carries no mark, so the carry acts put the question's options after the
marked lines.

A second pass also reads only the reply rewritten after the block. The rest
of the turn still holds the draft the block asked to rewrite, and a line only
that draft carries is one the rewrite already answered.

A first pass reads every message of the turn, and leaves out each line of an
earlier message that the PostToolBatch record holds, since that pass already
sent the model the line. Every line of the final reply counts, including one
an earlier message also carried, so a mark the reply holds still blocks. A
line of an earlier message that the PostToolBatch pass never sent is checked
as before.

## The uv launcher and where it installs

The floor is Python 3.14, because no supported machine runs below it, and uv
is required. `hooks/with-python.sh` runs each hook script with
`uv run --python 3.14 --no-project`, so a 3.14 interpreter runs it even where
the system `python3` is older, and the launcher never falls back to the
system Python.

Everything the launcher installs goes in `${CLAUDE_PLUGIN_DATA}`, never in
`$HOME/.local/bin` or another home path. The harness exports that variable to
every hook as "the plugin's persistent data directory, for dependencies and
state that should survive plugin updates", and describes the pattern of
checking for the dependency on first use and installing on a miss
(<https://code.claude.com/docs/en/hooks>). The launcher resolves uv in this
order:

1. `uv` on `PATH`.
2. `${CLAUDE_PLUGIN_DATA}/bin/uv`.
3. Astral's standalone installer, run with
   `UV_INSTALL_DIR="${CLAUDE_PLUGIN_DATA}/bin"` and `UV_NO_MODIFY_PATH=1`,
   which edits no shell profile.

It also sets `UV_PYTHON_INSTALL_DIR` and `UV_CACHE_DIR` under
`${CLAUDE_PLUGIN_DATA}`, so a downloaded 3.14 and uv's cache land there too,
beside the `verify-marks` record the hooks keep in the same directory. Where
`CLAUDE_PLUGIN_DATA` is unset, as outside the harness, the launcher fails
through the path below before it resolves or installs anything, so nothing is
written to a home directory.

## What the launcher hands back when it cannot run a hook

`hooks/with-python.sh` runs before any hook script, so a failure there
(no `CLAUDE_PLUGIN_DATA`, or no uv and no way to install one) is the one
output no Python code can shape. It still follows the contract that every
output reaches the model. A
non-zero exit shows the user a hook error and the model nothing
(<https://code.claude.com/docs/en/hooks>), so on failure the launcher reads
`hook_event_name` from the payload and prints the event's own model-facing
JSON on stdout with exit 0, naming uv and the cause, with the same text as
`systemMessage`:

- SessionStart, SubagentStart and PostToolBatch carry it as
  `hookSpecificOutput.additionalContext`.
- Stop and SubagentStop block with `reason`, and say nothing once
  `stop_hook_active` is set, so the failure sent once does not loop to the
  harness's cap.

A payload with no readable event falls back to one stderr line and exit 1,
since there is no event field to put the text in. `tests/test_with_python.py`
holds each form.

## Why delivery runs on both start events

Enforcement on its own would correct a model against something nothing taught
it, so the teaching ships with it. `rule-text/epistemic-marks.md` holds the
rule text, and `hooks/deliver-rule.py` hands it over at every start. It is
the one output with no `systemMessage`: the text is the same at every start,
and a mirror would print the whole rule into the user's transcript each time.
The user reads it in `rule-text/epistemic-marks.md`.

On `SessionStart` the delivery entry in `hooks/hooks.json` has no matcher, so
it runs on every source of a session start, compaction included. Injected
context does not outlive a compaction, and each firing restores it, per
<https://code.claude.com/docs/en/hooks>.

It runs on `SubagentStart` too, and that half is not a courtesy. The
verification pass matches literal tokens, so a spawned agent that was never
taught the vocabulary writes no mark, the scan comes back empty, and the pass
is inert. Teaching is what produces the signal enforcement exists to find.
`test_the_wiring_delivers_on_both_starts` in `tests/test_delivery.py` reads
`hooks/hooks.json` and fails if delivery is wired to only one of the two
starts.

## Independence from every other plugin

`epistemic-marks` installs and works alone. It assumes no sibling plugin is
installed, imports nothing from one, constructs no path into a home
directory, a marketplace cache, or another plugin root, and changes no
behavior depending on whether one is present.

This constraint is the reason the plugin ships its own rule text at all. Were
a rule corpus elsewhere allowed to carry the stem, delivery would be someone
else's job and this plugin would enforce a vocabulary it does not own.

Two plugins registering the same start event independently is the correct end
state, not a collision: the harness merges hook arrays across plugins, each
injects its own context, and neither orders the other.

**What it buys.** The plugin installs and works on a machine that has never
seen a rule corpus. There is no install order, no optional dependency, and no
behavior that differs between two machines because of what else is on them.

**What it sacrifices.** This plugin ships and maintains its own copy of a rule
written in the corpus prose form. The two can drift, with only
`tests/test_delivery.py:58` watching the half that lives here — and what
it compares is the token set, not the wording.

## What this leaves to whoever changes the plugin

`rule-text/epistemic-marks.md` must teach exactly the tokens
`epistemic_marks/marks.py` enforces, and no others. Its wording and structure
are otherwise free. Running the tests after a change to either side keeps the
two in step.

A new mark takes a label, two instructions, and a place inside or outside
`RELAYING`. `RELAYING` is the set a delegate's Stop and PostToolBatch passes leave
standing for the report rather than resolving in place; a label nobody placed reads as
non-relaying by default and strands a delegate on a question only someone
above it can answer. The caller's mark and the standing question are two
tokens because a caller receiving one token for both "my caller can settle
this" and "a person must" could not tell the two apart.

## Testing

From the plugin directory, with Python 3.14 or later:

```sh
uv run --no-project --python 3.14 python -m unittest discover -s tests -q
```

The tests need only the standard library and read nothing outside the plugin.
`tests/test_python_floor.py` parses every shipped module at Python 3.14, and
`tests/test_with_python.py` holds the uv launcher to the same floor.

To check an installed copy without a session, feed each hook its input by
hand. `PLUGIN_DIR` is the `installPath` from `claude plugin list --json`, or
`readFromFolder` where that key is present.

```sh
printf '%s' '{"hook_event_name":"SessionStart"}' | bash "PLUGIN_DIR/hooks/with-python.sh" "PLUGIN_DIR/hooks/deliver-rule.py"
```

prints JSON that starts
`{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<!-- rule: epistemic-marks -->`.

```sh
printf '%s' '{"stop_hook_active":false,"last_assistant_message":"Nobody else calls it [?]."}' | bash "PLUGIN_DIR/hooks/with-python.sh" "PLUGIN_DIR/hooks/verify-marks.py"
```

prints JSON that starts `{"decision": "block"`. With `(src/a.py:12)` in place
of the mark, it prints nothing and exits 0.
