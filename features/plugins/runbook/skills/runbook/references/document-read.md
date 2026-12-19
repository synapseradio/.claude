# `document read`

For every `document read` call, optimize for reading a planning document a step, a question, or your material names.

## Call

```bash
runbook document read --runbook [rb] <<'JSON'
{"name": "[the document's name, as status lists it]"}
JSON
```

## Response

- The text starts below the blank line.

## Refused

Each file below is in the directory this file is in.

- `document_missing` -> read `refused/document_missing.md`
