# Lanes

Read this when the size pass answers lanes: workers change one git repository at the same time. A lane gives each worker a branch and a working tree of its own, so one worker's half-finished edit leaves another's checks alone, and the trunk receives each lane as one commit.

The plan decides which units become lanes, which paths each lane owns, what each lane is based on, and which lanes run at the same time. The `worktrees` skill holds how a lane's worktree is created, provisioned, committed in, landed, and removed, and the plan leaves each of those commands to it. Load `worktrees` through the Skill tool before the Gather lines below, so the plan asks for nothing the skill settles another way.

## Terms

- trunk: the branch every lane lands on
- primary checkout: the repository's original working tree, from which every lane's worktree is created
- lane: one or more work units on a branch of their own, in a git worktree of their own, owning files and regions no other running lane owns, and landing on the trunk as one commit
- base: the branch a lane is created from: the trunk, or another lane's branch where the lane stacks on it
- lane entry: the lane's part of the plan, what the coordinator acts on
- lane file: the lane's run-book file, `lane-[branch].md`, what its worker acts on

## Gather

Run these reads as one batch of parallel calls, so the questions they raise reach the ask pass together.

- Turn units into lanes. Give each unit a lane of its own, with two exceptions: units that rewrite the same function or region join one lane, in the order they rewrite it, and a chain of small units one worker takes joins one lane. Units that change different regions of one file keep their own lanes, each owning its region.
- Choose each lane's base. A lane starts from the trunk as it stands when the lane's wave begins, so later waves start on everything landed. A lane stacks on another lane's branch only where it needs that lane's code before it lands; it then lands after its base.
- Find early starts. A lane in a later wave whose red tests rest on fixed contracts alone can be created with the first wave and write those tests while it waits.
- Take the trunk and the primary checkout from the tool detection's output. Where its `trunk_source` is anything but `origin/HEAD`, write a must verify line for the trunk.
- Name for each lane the exact command that runs only the tests it adds or changes, through the runner's file or name filter, and what its commit hook already runs, so the worker leaves both the suite and the hook's work unrun. Name also, by exact name, each skill you loaded while planning that bears on a lane's task.
- Find the commands that install what a lane's checks need in a fresh worktree, as each lane's provisioning. The `worktrees` skill's Create section settles whether a hook already runs them and whether to propose one.
- Hand to the settle pass, as a plan-changing fork, each hook step the `worktrees` skill's Races section has you find sharing state between lanes.
- Write a lane line per lane in the readiness file: `- lane: [branch] | units: [names] | base: [branch] | wave: [number] | worker: [agent]`.

## Write

Fill one lane entry and one lane file per lane, then one finish block, from the lane template. The lane entry goes in the plan's Work section, and the lane file goes in the run book.

- List in each lane's owns line every path its units change, with the functions or regions the lane owns in each path another lane also changes. The entry and the file carry the same line.
- Write each unit in the lane file as what it makes true, and leave its test cases to the worker.
- Put each lane's checks, with their results on the trunk, in its lane file. The plan's Tooling and Verification hold only the checks the coordinator runs.
- Give each lane one worker and one lane file. Where a lane's work runs as a sequence of agents, such as a test writer ahead of the implementation, name the sequence in the file's delegates line and leave each of those prompts to the worker.
- Leave every command that creates, provisions by hook, commits in, squashes, lands, or removes a worktree to the `worktrees` skill. State once in Constraints that the coordinator and each lane's worker load the `worktrees` skill through the Skill tool before their first change and follow it for each of those acts, and name `worktrees` in each lane file's skills line.
- State in Constraints that a request arriving mid-work joins the lane whose functions or regions it rewrites, or waits until that lane lands, and otherwise becomes a new lane through an entry and a file of its own; that the trunk is pushed only with approval, after the finish block's suites pass; and, where the finish block has a simplify line, that every lane's worker and delegates leave simplifying to the finish.

## Verify

Back to gather where one fails:

- Each function or region stands in one lane, and each path two lanes share names each lane's part.
- Each stacked lane lands after its base, and each lane's wave follows the waves of the lanes it waits on.
- Each lane's checks pass on the trunk today, or its lane file says which fail and why.

Back to write where one fails:

- Each lane entry and each lane file holds every line of its template, with every command that creates, squashes, lands, or removes a worktree left to the `worktrees` skill.
- The plan holds no lane's checks and no lane's behaviors; each sits in its lane file.
- The plan's Constraints send the coordinator and each lane's worker to the `worktrees` skill, and each lane file's skills line names it.
