# Settle

For every settle pass, optimize for each unknown sorted to the one place that can close it.

Entered: the gather pass ends, a later pass sends an unknown here, or `reopen` returned planning here.

## Steps

Act in this order.

1. Sort each unknown and each plan-changing fork met so far by the first arm that fits, and add each record an arm calls for with `record add`.

   ```text
   settle
     | every result of it stays inside one unit record's owned paths
         = leave it to whoever works that unit; the write pass states it in
           that unit's record as what its worker settles alone
     | only the work observes it
         = a plan arm: the fork is written into the plan in the write pass,
           with the act under each result -> add a must-determine record for
           each act only the user chooses
     | a source or a check not yet run settles it
         = a must-verify record, with the check
     | otherwise, a choice between approaches included
         = a must-determine record, with each approach's tradeoff
   ```

2. Run `status` and read `open`.

## Next

Take the first arm that fits.

```text
next
  | open.must_verify holds an id
      = pass move to gather
  | open.must_determine holds an id
      = pass move to ask
  | otherwise
      = pass move to write
```
