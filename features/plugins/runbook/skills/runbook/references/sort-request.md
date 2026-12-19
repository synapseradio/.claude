# Sort a request

For every request that arrives beside the plan, optimize for a request that stands in the records before the next step runs.

Entered: the user or whoever started you asks for something other than an answer to what the pass put to them: a fix on the side, work to do before the rest, or a change to the work itself.

## Steps

1. Run `status`, and note `stage`, `pass`, and `wait`.
2. Sort the request by the first arm that fits.

   ```text
   sort request
     | stage is approved, and it changes the plan
         = where status gives the run as running or finishing, have it
           stopped with run stop, on the user's word -> run reopen -> add
           the change to the plan's amendments with plan set -> where it
           changes the intent record or a story record, write it into
           those records with record set, the intent record set to open,
           and pass move to align; otherwise carry on at the settle pass
     | it changes what the work is: the intent record or a story record
       would read differently with it
         = write it into those records with record set, the intent record
           set to open -> pass move to align
     | it is foundation for this plan: a later unit would build on its
       result, or wait on it
         = pre-foundational work -> add a side record for it with record
           add -> read delegate-mission.md and run it on the request now
     | no path it names appears in a unit record's owns or in a known
       record
         = side work -> add a side record for it with record add -> read
           delegate-mission.md and run it on the request now, on paths no
           planned unit owns
     | otherwise
         = ask its sender which of these it is, by asking.md
   ```

3. Show which arm the request took, and the pass planning carries on at.

Where a further request arrives while a mission is out, take these steps on it too.

Ends: the request stands in the records, as changed intent or story records, as an amendment, or as a side record.

Next: after an arm that moved the pass, that pass, from its first step. After the first arm's other branch, the settle pass, from its first step. Otherwise the pass step 1 noted, from its first step.
