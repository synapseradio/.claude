# Asking

For every question you put to someone, optimize for a question with context enough that its reader can reasonably decide or source its answer from the question alone.

Entered: a pass or a procedure has a question for the user or for whoever started you.

## Terms

- asking call: one AskUserQuestion call holding one to four questions

## Who answers

Send each question by the first arm that fits, tested in this order.

```text
answer
  | the request states the answer, or states that the user confirms
      = take it as the user's answer
  | another agent started you, or the request says nobody answers
      = store the wait with wait set, as an answer from the caller -> send
        the records and the open questions to whoever started you, by
        message where your tool list holds a message tool and as your
        output otherwise -> stop, and write nothing further until an
        answer arrives
  | your tool list holds AskUserQuestion
      = store the wait with wait set, as an answer from the user -> ask in
        an asking call
  | otherwise
      = show that the session holds no AskUserQuestion -> store the wait
        with wait set, as an answer from the user -> put the questions in
        a message that ends the turn
```

## The question

- Write each question to make sense standalone, even if that question is part of a question ladder, naming the items it asks about with clarity on why it is being asked. The dialog can cover the message text before it, so the question and its options are all the user is sure to see.
- Put an artifact a question reviews, the intent and story records for one, in the `preview` field of each option that accepts it.
- Put every question open at the same moment into one asking call. With more than four open, send the four whose answers decide the most, then the rest in the next call.
- Where a skill in the session's skill list words questions, send its wording in an asking call.
- Ask for a plan's approval through ExitPlanMode alone.
- Let message text carry what you show and report, and end it with no question to the user, a numbered list of open questions included. Only the last arm above puts a question in message text.

## The answer

When the answer arrives, run `wait clear`.

Ends: each question has its answer, and no wait is stored. Next: the step that sent you here.
