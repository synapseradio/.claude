# `record set`

For every `record set` call, optimize for a record that reads as the newest evidence leaves it.

## Call

```bash
runbook record set --runbook [rb] <<'JSON'
{"id": "[the record's id]",
 "[a field of the record's kind]": "[its new value, whole; repeat for each field that changes]"}
JSON
```

A status move takes one of these objects, whole, in place of the object above.

```json
{"id": "[the intent record's id]", "status": "confirmed",
 "confirmed_by": {"who": "[who confirmed]", "words": "[their words, quoted]"}}

{"id": "[a must-verify record's id]", "status": "checked",
 "known": {"text": "[what the check showed]", "source": "[the path and line, the URL, or the command that showed it]"}}

{"id": "[a must-determine record's id]", "status": "answered",
 "decision": {"text": "[the answer, as a settled choice]", "source": "[said | shown | inferred]", "where": "[where it was said or shown, or what it was inferred from]"}}

{"id": "[a side record's id]", "status": "landed",
 "commit": {"sha": "[the SHA the report gave]", "subject": "[the commit's subject]"}}

{"id": "[an intent, decision, or contract record's id]", "status": "[open | confirmed | fixed]"}
```

## Fill

- Pass the id and only the fields that change, each filled as `record-add.md`, in the directory this file is in, describes it.
- Send each field whole, an array with every entry it keeps. An empty array clears the stored one.
- Set a unit's `parent` to `null`, unquoted, to place the unit under no unit.
- Send a status move with the evidence object its row above shows, and an evidence object only with its status move.

## Response

- `created` lists the id of each record the move wrote. Cite those records by these ids.

## Refused

Each file below is in the directory this file is in.

- `record_missing` -> read `refused/record_missing.md`
- `parent_cycle` -> read `refused/parent_cycle.md`
- `status_move_made` -> read `refused/status_move_made.md`
