# Align

For every align pass, optimize for an intent record and story records the user confirmed in their own words.

Entered: the skill loads, or a later pass or `sort-request.md` sends planning here with the intent record set to open.

## Terms

- reading: one meaning the request can hold for the problem the work solves or the result the user expects

## Steps

Act in this order, one step per message. Each file a step names is in this directory; read it whole before you take that step.

1. Take `[rb]`. Where your prompt names a run book created for you, that path is `[rb]`: run `status`. Otherwise run `open`.
2. Read `story-form.md`.
3. Add the intent record and the story records `story-form.md` calls for, from the request's own account of the work, with `record add`. Hold each answer the request supplies for step 7.
4. Look for AskUserQuestion in your own tool list, a deferred tool counted. Add a tool record with the job `asking` that says whether the session holds it, with `record add`, and show that.
5. Find the readings. List each phrase in the request that two people could take to mean different code or a different result; each is an open reading. Then run every read, check, and measurement whose result holds under every reading still open, each by `delegate-question.md`: each file and source the request names, the state of each check on the branch the work builds on, and what would tell each open reading from the others. Bring the result of each one still running into the next question. Evidence goes into a question and never answers it, so a reading stays open until the user's answer closes it. The step is done when each of these has run once or runs in the background.
6. Show the intent and story records, then ask what the work is, by `asking.md`. With no open reading, ask exactly one question: whether the records say what the work is. With one or more, ask one question per open reading, with its meanings as the options. Give each question the known records that bear on it.
7. Write each answer into the records with `record set`, and show the changed records. Repeat steps 5 to 7 until the user confirms the records as last shown, running in step 5 only what an answer opened. Then set the intent record to confirmed, with who confirmed and their words, and show both.

## Through the pass

- Ask insightful questions focused only on what the work is until you have certainty that you are aligned with the user on what needs to be done and what is expected of it. Every question of approach, of risk, tradeoff, contracts, or of a fact only the user holds waits as a must-determine record for the ask pass.
- Hold every size, unit, and contract record, every plan field, and every read whose result holds under only one open reading until the intent record reads confirmed.
- Store a sketch or a note made here that a later pass needs whole with `document put`.
- Open each later message that presents the plan with the confirmed records and who confirmed them.

## Next

```text
next
  | step 7 set the intent record to confirmed
      = pass move to size
```
