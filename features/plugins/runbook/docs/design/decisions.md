# Decisions on the specification's gaps

Each row answers one gap of the specification's gap index (section 3 of `~/.scratchpad/-claude/runbook-improvements/runbook-formal-specification__11-46AM_19-12-2026.md`), G1 to G38. A gap is closed in this round, accepted as it stands, or has no case left, where the removal of subplans or of planning events took away what the gap was about. "Carried in" names the section of `command-line.md` that states the decision, or the section of `references.md` where reference text carries it.

| gap | what the specification found | decision | carried in |
| --- | --- | --- | --- |
| G1 | no field records a running loop, the step reached in a pass, or settled judge items | accepted as it stands: the script stores no new planning progress | `command-line.md` 1.5 |
| G2 | a reopen leaves a live run running, and a later `approve` drops its workers | `reopen` is refused while a run is running or finishing, and a landing needs a live run | `command-line.md` 3.7, 3.29 |
| G3 | `publish` and `approve` never read a run book's parent | no case left: subplans and nested run books are removed | `command-line.md` 4 |
| G4 | every move resets the wait, and only one wait is held | one wait is kept, and a move leaves it standing | `command-line.md` 3.6 |
| G5 | the prose and the script order the moves out of size differently | the script holds the legal moves and their gates and prints no next step; the order of moves lives in each pass reference's Next guard | `command-line.md` 3.5 |
| G6 | the prose and the script name different moves into write | the script holds the legal moves and their gates and prints no next step; the order of moves lives in each pass reference's Next guard | `command-line.md` 3.5 |
| G7 | the prose and the script order the moves out of write differently | the script holds the legal moves and their gates and prints no next step; the order of moves lives in each pass reference's Next guard | `command-line.md` 3.5 |
| G8 | sort a request's intent arm moves to align, which approval refuses | after approval, a request that changes the intent reopens to settle and then moves to align | `command-line.md` 3.5, 3.7 |
| G9 | only the move into write checks for open must-verify or must-determine records | `publish` and `approve` refuse while a must-verify or must-determine record is open | `command-line.md` 3.9, 3.10 |
| G10 | the prose and the script order the moves out of verify differently | the script holds the legal moves and their gates and prints no next step; the order of moves lives in each pass reference's Next guard | `command-line.md` 3.5 |
| G11 | the prose and the script order the moves out of exit differently, and the script suggests one | the script holds the legal moves and their gates and prints no next step; the order of moves lives in each pass reference's Next guard | `command-line.md` 3.5 |
| G12 | nothing refuses `publish` while a subplan reads out | no case left: subplans are removed | `command-line.md` 4 |
| G13 | `return` writes into the parent at any parent stage | no case left: subplans and nested run books are removed | `command-line.md` 4 |
| G14 | an agent-started planner without a parent ends with its stage at planning, exit | accepted as it stands | `command-line.md` 5 |
| G15 | `approve` reads no verdict and appends no event | `approve` names its reason and compares the plan-mode file, with no verdict | `command-line.md` 3.10 |
| G16 | the prose reads every `approve` exit 1 as a changed plan | `approve` names one reason per cause, with no verdict | `command-line.md` 3.10 |
| G17 | the move from `handed_back` to settle is legal with no flag | no case left: the stage `handed_back` is removed | `command-line.md` 4 |
| G18 | the overlap check skips blocked workers | the overlap check counts blocked workers | `command-line.md` 3.27 |
| G19 | an agent spawned and not yet logged leaves no record | accepted as it stands: the script stores no new planning progress | `command-line.md` 1.5 |
| G20 | a worker blocked or failed on attempt 2 accepts no spawn, and no move leaves that state | a start after a second failure is refused with a reason alone; only a start after a report of `failed` counts | `command-line.md` 3.27 |
| G21 | `land` reads no stage or run state | a landing needs a live run, and a unit takes one landing for good | `command-line.md` 3.29 |
| G22 | record and file writes read no stage | record and plan writes are refused after approval; a note, a context file, a log, and a handoff note are accepted | `command-line.md` 1.4 |
| G23 | a status move does not read the current status | a repeated status move is refused | `command-line.md` 3.12 |
| G24 | a mission's step 4 handles only a report it can set to landed | every question goes to whoever started the agent | `references.md` 2.5 |
| G25 | the script sets no nesting limit | accepted as it stands | `command-line.md` 5 |
| G26 | the prose's size answers are free text, and the script routes on exact text | a size answer takes fixed values | `command-line.md` 3.11 |
| G27 | the script prints tool leverage for the asking tool's record too | tool leverage skips the asking tool | `references.md` 2.4 |
| G28 | the script prints add-on text on every call, not when the prose says | no reference says what a command prints, and the text a pass acts on is the reference the pass names | `references.md` 2.3 |
| G29 | the script prints Write sections the prose does not name | no reference says what a command prints, and the text a pass acts on is the reference the pass names | `references.md` 2.3 |
| G30 | text a pass acts on is printed only in an earlier pass | no reference says what a command prints, and the text a pass acts on is the reference the pass names | `references.md` 2.3 |
| G31 | the request's words, open readings, and the step reached are held only in context | accepted as it stands: the script stores no new planning progress | `command-line.md` 1.5 |
| G32 | the answer guard tests for a user before it tests for a starting agent | the answer guard tests first whether an agent started the planner | `references.md` 2.5 |
| G33 | the coordinator is told to edit `plan.md` after approval | record and plan writes are refused after approval; a note, a context file, a log, and a handoff note are accepted | `command-line.md` 1.4 |
| G34 | no wait has a timeout | accepted as it stands | `command-line.md` 5 |
| G35 | nothing says what happens where no user can lift plan mode | every question goes to whoever started the agent | `references.md` 2.5 |
| G36 | `approve` hashes `plan.md` and not the plan-mode file | `approve` compares the plan-mode file with the published hash and names its reason, with no verdict | `command-line.md` 3.10 |
| G37 | the run log's writers differ between the prose and the script | no case left: the script logs no planning event | `command-line.md` 1.5 |
| G38 | no counter bounds a cycle of passes | accepted as it stands | `command-line.md` 5 |
