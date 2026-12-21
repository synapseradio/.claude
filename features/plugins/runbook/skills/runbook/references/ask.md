# Ask

For every ask pass, optimize for insightful questions that minimize your ignorance, maximize clarity, and can be backed by evidence or further conversation with the user.

Entered: the settle pass ends with a must-determine record open.

## Steps

Act in this order. Each file a step names is in this directory; read it whole before you take that step.

1. Put the open must-determine records to the user in grouped rounds, each question with its evidence by path, by `asking.md`.
2. Set each record to answered with its answer, with `record set`. A question the request directs you to settle yourself is answered by you, as inferred, with what you inferred it from.
3. Where an answer settles how this setup keeps two workers' changes apart, add the isolation size record from it with `record add`: the mechanism, by the name the answer gives it, or `one-at-a-time` where the answer chose waits between units.
4. Where step 3 named a mechanism, read `gather-lanes.md` and follow it now. Where it chose waits, add each wait to its unit record with `record set`.
5. Where step 4 added a wait, run `waves`, and add waits until it answers a widest of 1.

## Next

Take the first arm that fits.

```text
next
  | an answer changed the text of the intent record or a story record
      = pass move to align
  | an answer or a step of this pass added a must-verify or must-determine
    record, or an answer contradicts a known record
      = pass move to settle
  | otherwise
      = pass move to write
```
