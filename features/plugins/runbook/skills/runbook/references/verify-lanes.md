# Verify: lanes

Read in the verify pass where the isolation size record names a mechanism.

Uses the terms of `gather-lanes.md`; read it where you do not hold it.

For every verify pass on a plan's lanes, optimize for checks that each fail on one named defect.

## Back to gather

- Each lane whose base is another lane lands after that lane, and each lane's wave follows the waves of the lanes it waits on.
- Each lane's checks pass on the trunk today, or its worker's `checks` say which fail and why.
- The named mechanism keeps each worker's unfinished change out of every check another lane runs: no lane's check reads a path, a cache, or a service another lane writes.

## Back to write

- Each lane's worker states each act on the lane's copy as the mechanism's command or instruction.
- The plan's fields hold no lane's checks and no lane's behaviors.
- Each lane's `isolation_rules` states the isolation guarantee and names the mechanism, and the plan's `constraints` send the coordinator and each lane's worker to it.
