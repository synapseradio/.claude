# Gather: lanes

Read where the isolation size record names a mechanism: in the gather pass at the step that adds that record, or in the ask pass where an answer names the mechanism.

For every plan whose workers run side by side, optimize for lanes whose every act is stated in the mechanism's own terms.

## Terms

- trunk: the branch every worker's change lands on
- mechanism: what the installing setup uses to give each worker a copy of the repository's files that no other worker's unfinished change reaches, such as a separate checkout per worker or a container per worker
- lane: one worker's copy under that mechanism, holding that worker's units, owning files and regions no other running lane owns, and landing on the trunk as one recorded change
- lane name: the name of the unit the lane holds, the first where it holds two
- base: what a lane's copy starts from: the trunk, or another lane's change where the lane builds on it before it lands

## Rules

Where a rule below needs a read, run it by `delegate-question.md`, and start every such read in one message, so the questions they raise reach the ask pass together.

- Give each worker one lane. A lane holds one unit, and two units share a lane only where they share a worker: the same entry stands in the `owns` of both unit records, and the lane takes them in the order they rewrite it. Units that change different regions of one file keep their own lanes, each owning its region.
- Choose each lane's base. A lane starts from the trunk as it stands when the lane's wave begins, so later waves start on everything landed. A lane starts from another lane's change only where it needs that lane's code before it lands; it then lands after its base.
- Find early starts. A lane in a later wave can have its copy created with the first wave, and write its first tests while it waits, where every contract its units consume reads fixed.
- Take the trunk from what `tools` answered for the repository.
- State the four acts each lane needs, in the mechanism's own terms: what creates its copy from its base, how its worker commits there, how its change lands on the trunk, and what removes the copy. Give each as an exact command, or as the name of the instruction of the setup that holds it. An act you cannot state becomes a must-verify record, added with `record add`.
- Name for each lane the exact command that runs only the tests it adds or changes, through the runner's file or name filter, and what its commit hook already runs, so the worker leaves both the suite and the hook's work unrun. Name also, by exact name, each skill in the session's list that holds the mechanism's acts or bears on a lane's task.
- Find the commands that install what a lane's checks need in a new copy, as each lane's provisioning, and whether the setup already runs them when it creates one.
- Read each hook the lanes run, the repository's commit hooks and the mechanism's own, for a step that shares a cache, a lock, or an output path with a step another lane may run at the same moment. Hold each one for the settle pass as a plan-changing fork.
- Add a decision record, as inferred, for each lane that holds two units and for each lane whose base is another lane, naming the lane, its units, and its base.
