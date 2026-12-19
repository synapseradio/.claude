# Size

For every size pass, optimize for two answers taken from what the records already hold, before any unit is cut.

Entered: the align pass ends, or the gather pass sends planning here.

## Steps

Act in this order.

1. Run `record list`.
2. Answer each of the two questions below by the first arm of its guard that fits. Add a size record for each with `record add`, with the count or the quoted words that decided it. On a later entry, change a size record whose answer now differs with `record set`.

   ```text
   repos
     | 2 or more repositories hold a file the story records or the known
       records name as changing
         = several
     | otherwise, no file being named yet included
         = one

   sessions
     | a story record or a known record names an event outside the session
       that the work waits on, such as a deploy, a review, or another
       person's act
         = several
     | otherwise
         = one
   ```

## Through the pass

Answer only these two questions here. Who works the plan, how many units it has, which units hold units of their own, and whether workers need isolation are read after the gather pass cuts the units.

## Next

```text
next
  | a size record answers each of the two questions
      = pass move to gather
```
