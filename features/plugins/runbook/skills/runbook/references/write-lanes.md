# Write: lanes

Read in the write pass where the isolation size record names a mechanism.

Uses the terms of `gather-lanes.md`; read it where you do not hold it.

For every lane you write, optimize for a worker object whose lane fields state every act in the mechanism's own commands.

## The worker's lane fields

- `lane`: the lane name. Give each lane one worker.
- `base`: the state the lane's copy starts from, as the gather pass chose it.
- `workspace`: each exact command by which the mechanism creates the lane's copy from its base.
- `isolation_rules`: the isolation guarantee, stated once, in the words the skill's entry file glosses it with, then what in this setup provides it and each rule of it the worker follows.
- `landing_steps`: each step by which this setup commits in the copy and lands the change on the trunk, with its exact commands, and what removes the copy where landing does not.
- `provisioning`: the commands that install what the lane's checks need in a new copy. Leave it out where the setup already runs them when it creates one.
- `early_start`: only for a lane the gather pass found an early start for: the earlier wave whose steps create its copy, and the command that brings the trunk's new commits into it.
- `checks`: the lane's checks, with their results on the trunk. The plan's fields hold only the checks the coordinator runs.
- `delegates`: where a lane's work runs as a sequence of agents, such as a test writer ahead of the implementation, name the sequence, and leave each of those prompts to the worker.

## The units of a lane

- List in the `owns` of each unit the lane holds every path it changes, with the functions or regions the lane owns in each path another lane also changes.
- State each unit as what it makes true, and leave its test cases to the worker.

## The plan's fields

- Put each command that creates a lane's copy in the `create` list of the wave that makes it: the lane's own wave, or the earlier wave of its early start.
- State in `constraints` that the coordinator and each lane's worker follow the mechanism for every act that creates, commits in, lands, or removes a lane's copy.
- State in `constraints` that a request arriving mid-work joins the lane whose functions or regions it rewrites, or waits until that lane lands, and otherwise becomes a new lane after a reopen; and that the trunk is pushed only with approval, after the finish's suites pass.
- Where the finish gives an act over every lane's landed change to whoever started the coordinator, state in `constraints` that every lane's worker and delegates leave that act to the finish.
