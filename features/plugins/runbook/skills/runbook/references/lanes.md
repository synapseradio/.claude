# Lanes

Use this when the run book holds two or more unit records. A lane is one worker's own copy of the repository's files, which the installing setup provides. Lanes are how a plan keeps the isolation guarantee: each running worker owns files and regions no other running worker owns, and no worker's unfinished change reaches another worker's checks.

The plan keeps the first half of the guarantee itself, by deciding which paths and regions each worker owns. The setup keeps the second half, through whatever mechanism it has for giving each worker a copy of its own. The plan names that mechanism and carries its acts in the mechanism's own terms, and this reference names none.

## Terms

- trunk: the branch every worker's change lands on
- mechanism: what the installing setup uses to give each worker a copy of the repository's files that no other worker's unfinished change reaches, such as a separate checkout per worker or a container per worker
- lane: one worker's copy under that mechanism, holding that worker's units, owning files and regions no other running lane owns, and landing on the trunk as one recorded change
- lane name: the name of the unit the lane holds, the first where it holds two
- base: what a lane's copy starts from: the trunk, or another lane's change where the lane builds on it before it lands
- lane entry: the lane's part of the plan, what the coordinator acts on
- lane file: the lane's run-book file, `lane-[unit name].md`, what its worker acts on

## Gather

Where a line below needs a read, run it by the skill's loop Delegate a question, and start every such read in one message, so the questions they raise reach the ask pass together.

- Write the isolation size line once `runbook waves` exits 0, by the first arm that fits. A source names the mechanism where it says how this setup keeps two workers' changes apart.

  ```text
  isolation answer
    | `widest` in what `runbook waves` prints is 2 or more, and a tool
      line, a skill in the session's list, or the repository's
      instructions names the mechanism
        = the mechanism, by the name that source gives it
    | `widest` is 2 or more
        = a must determine line that asks how this setup keeps two
          workers' changes apart, offering as its other option waits
          between units until `widest` is 1
    | otherwise
        = `one worker at a time`
  ```

  Where the answer names a mechanism, every worker gets a lane, and the lines below apply. Where it reads `one worker at a time`, the plan has no lanes, each worker's file is a `unit-` file, and the rest of this reference stays unused.
- Give each worker one lane. A lane holds one unit, and two units share a lane only where they share a worker: the same entry stands in the `owns` of both unit records, and the lane takes them in the order they rewrite it. Units that change different regions of one file keep their own lanes, each owning its region.
- Choose each lane's base. A lane starts from the trunk as it stands when the lane's wave begins, so later waves start on everything landed. A lane starts from another lane's change only where it needs that lane's code before it lands; it then lands after its base.
- Find early starts. A lane in a later wave can have its copy created with the first wave, and write its first tests while it waits, where every contract its units consume reads `fixed`.
- Take the trunk from what `runbook tools --repo [a path in the repository]` prints. Where its `trunk_source` is anything but `origin/HEAD`, write a must verify line for the trunk.
- State the four acts each lane needs, in the mechanism's own terms: what creates its copy from its base, how its worker commits there, how its change lands on the trunk, and what removes the copy. Give each as an exact command, or as the name of the instruction of the setup that holds it. An act you cannot state becomes a must verify line.
- Name for each lane the exact command that runs only the tests it adds or changes, through the runner's file or name filter, and what its commit hook already runs, so the worker leaves both the suite and the hook's work unrun. Name also, by exact name, each skill in the session's list that holds the mechanism's acts or bears on a lane's task.
- Find the commands that install what a lane's checks need in a fresh copy, as each lane's provisioning, and whether the setup already runs them when it creates one.
- Read each hook the lanes run, the repository's commit hooks and the mechanism's own, for a step that shares a cache, a lock, or an output path with a step another lane may run at the same moment. Each one lets an unfinished change reach another worker's checks, so hand it to the settle pass as a plan-changing fork.
- Write a decision line, inferred, for each lane that holds two units and for each lane whose base is another lane, naming the lane, its units, and its base.

## Write

Fill one lane entry and one lane file per lane, then one finish block. `runbook show lane-block` prints the lane entry and the finish block, and `runbook file new` with a `lane-[unit name].md` name writes each lane file from its template. The lane entry goes in the plan's Work section, and the lane file goes in the run book.

- List in each lane's owns line every path its units change, with the functions or regions the lane owns in each path another lane also changes. The entry and the file carry the same line.
- Write each unit in the lane file as what it makes true, and leave its test cases to the worker. Give the lane entry one line that says what the lane's units make true.
- Put each lane's checks, with their results on the trunk, in its lane file. The plan's Tooling and Verification hold only the checks the coordinator runs.
- Give each lane one worker and one lane file. Where a lane's work runs as a sequence of agents, such as a test writer ahead of the implementation, name the sequence in the file's delegates line and leave each of those prompts to the worker.
- State the isolation guarantee once in the plan's Constraints, in the words this reference opens with, then the mechanism that provides it and the command or instruction for each of its four acts. State there that the coordinator and each lane's worker follow the mechanism for every act that creates, commits in, lands, or removes a lane's copy. Fill each lane entry's and each lane file's lines for those acts from that statement.
- Have each lane file's report line carry what a landing record needs: the base SHA the worker's change starts from and the landed SHA, with the branch and the rebase outcome where the mechanism gives them.
- State in Constraints that a request arriving mid-work joins the lane whose functions or regions it rewrites, or waits until that lane lands, and otherwise becomes a new lane through an entry and a file of its own; that the trunk is pushed only with approval, after the finish block's suites pass; and, where the finish block gives an act over every lane's landed change to whoever started the coordinator, that every lane's worker and delegates leave that act to the finish.

## Verify

Back to gather where one fails:

- `runbook waves --runbook [the run book]` exits 0: each function or region stands in one lane, and each path two lanes share names each lane's part.
- Each lane with another lane as its base lands after that lane, and each lane's wave follows the waves of the lanes it waits on.
- Each lane's checks pass on the trunk today, or its lane file says which fail and why.
- The isolation size line names a mechanism wherever `widest` is 2 or more.
- The named mechanism keeps each worker's unfinished change out of every check another lane runs: no lane's check reads a path, a cache, or a service another lane writes.

Back to write where one fails:

- Each lane entry and each lane file holds every line of its template, with each act on a lane's copy stated as the mechanism's command or instruction.
- The plan holds no lane's checks and no lane's behaviors beyond the one line per lane; each sits in its lane file.
- The plan's Constraints state the isolation guarantee, name the mechanism, and send the coordinator and each lane's worker to it.
- `runbook lint --runbook [the run book]` exits 0, which shows that no two workers of one wave own an overlapping path or region.
