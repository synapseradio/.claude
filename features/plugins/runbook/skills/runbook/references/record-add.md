# `record add`

For every `record add` call, optimize for one record that states one thing a later pass or an executor acts on, in the fields of its kind.

## Call

```bash
runbook record add --runbook [rb] <<'JSON'
[one object from the twelve below]
JSON
```

Send the object of the record's kind, with each bracket replaced by what it describes.

```json
{"kind": "intent",
 "text": "[what the work is, from the request's own account]"}

{"kind": "story",
 "text": "[As a (person and their role), (in the situation where the need arises), I want (what they do or see), so that (what it lets them do next).]",
 "done_when": "[an end state someone can observe, with the command, screen, or file that shows it]",
 "check": {"command": "[the command that shows done_when holds]",
           "result": "[its passing result]",
           "false_pass": "[each way the check could pass with the defect present, and what closes that]"}}

{"kind": "size",
 "question": "[repos | sessions | isolation]",
 "answer": "[for repos: one | several; for sessions: one | several; for isolation: one-at-a-time, or the mechanism's name]",
 "fact": "[the count, or the quoted words, that decided the answer]"}

{"kind": "tool",
 "job": "[asking for the asking tool; otherwise the job in a word or two, such as tracker or memory store]",
 "text": "[the tool by its exact name, and where you found it]"}

{"kind": "decision",
 "text": "[the settled choice]",
 "source": "[said | shown | inferred]",
 "where": "[where it was said or shown, as the message, the path and line, or the command; for inferred, what it was inferred from]",
 "status": "[open | confirmed; leave the field out for open]"}

{"kind": "known",
 "text": "[the fact]",
 "source": "[the path and line, the URL, or the command that showed it]",
 "read_on": "[the date it was read, as YYYY-MM-DD; leave the field out for today]"}

{"kind": "assumed",
 "text": "[what you hold without a source]",
 "evidence": "[what makes you hold it]"}

{"kind": "must-verify",
 "text": "[the fact still to be checked]",
 "check": "[the read or the command that settles it]"}

{"kind": "must-determine",
 "text": "[the choice only the user makes, with each option's tradeoff]"}

{"kind": "contract",
 "name": "[a short name; it becomes the record's id]",
 "status": "[fixed | open]",
 "boundary": "[what meets at this boundary: which code calls or reads which]",
 "declared_in": "[the file the declaration lives in]",
 "statement": "[the signature, the types, or the format, in full, as a consumer could paste it]",
 "language": "[the language of the statement, as a code block names it]",
 "data": "[what goes in and what comes out across the contract]",
 "open_detail": "[only for an open contract: what stays open, which unit closes it, and how that unit tells its consumers]",
 "relied_on_by": "[the callers, tests, or files that rely on it]",
 "change": "[stays | becomes]"}

{"kind": "unit",
 "name": "[a short name of letters, digits, dots, underscores, and hyphens; it becomes the record's id]",
 "changes": "[what the unit changes, in one sentence]",
 "owns": ["[each path the unit may change, as a path or as path#region]"],
 "parent": "[the name of the unit that holds this one; leave the field out for a unit no unit holds]",
 "provides": ["[each contract it implements, by name]"],
 "consumes": ["[each contract it builds against, by name]"],
 "waits": [{"unit": "[a unit it waits on]", "needs": "[the code it needs from that unit]"}],
 "makes_true": "[one sentence: what a person or a consuming unit observes once the unit lands]",
 "behaviors": ["[one behavior, with the command or the observation that shows it]"],
 "owes": "[each kind of output beyond the source: tests for each behavior, written and seen failing before the code that passes them; docs; a migration]",
 "known_in_advance": "[each fact planning found that reading the owned paths would miss, with its source; each skill to load before the first change, by exact name; or none]",
 "delegates": "[each part given to a delegate, with its steps]",
 "further": [{"label": "[two to four words naming a line made for this unit alone]", "text": "[that line: a procedure the worker follows that no other field holds]"}],
 "settle": "[the test cases, and everything inside the owned paths that no contract states; for a worker on haiku, numbered steps in place of these words, each with its path, its exact change, and its check]",
 "repository": "[the name of the repository it changes, as the plan's repositories field names it]",
 "edits": [{"path": "[a path, relative to the root]", "symbol": "[the exact symbol, or none]", "change": "[the change]"}],
 "test_first": "[the behavior the first failing test pins, and the reason it fails before the change]",
 "check": "[the command that runs only the tests this change adds or changes, its passing result, and the defect it catches]",
 "commit": "[the commit rule: through the repository's hooks, the message form, and what the hooks run]"}

{"kind": "side",
 "text": "[the work, and the paths it may change]"}
```

## Fill

- Send one record per call.
- Send at least `text` and `done_when` for a story, `name`, `status`, and `boundary` for a contract, and `name`, `changes`, and `owns` for a unit. Leave out every other field you do not hold yet, and add it with `record set`.
- Write a claim a source settles as a known record, and a claim you hold without one as an assumed record.
- Leave `provides`, `consumes`, `waits`, and `further` out of a unit that has none.
- Write each id you will cite later from the response, never from a guess at its number.

## Response

- `id` is the record's id. Use it in every `record set` and `record drop` call for this record.

## Refused

Each file below is in the directory this file is in.

- `id_taken` -> read `refused/id_taken.md`
- `record_missing` -> read `refused/record_missing.md`
- `size_exists` -> read `refused/size_exists.md`
