# Isolation and cleanup

A test gives the same result on any machine and leaves none of its files there.

runner
  | a skill covers the test runner = load that skill, and follow it for how to apply this page
  | otherwise = read the runner's documentation at the installed version, for where it puts temporary files and when it removes them

## Terms

- suite: the tests that share one setup
- sandbox: one directory, made for a single run, that holds everything the run's tests write
- declared tool: a program that the repository's setup files say it needs, its language's interpreter and its test runner included

## What a test may rely on

Rely on the repository's own files, its declared tools, and what the test builds.
Write each test as if everything else on the machine were missing or wrong.

| Part of the machine | What the test does |
| --- | --- |
| files | Writes only in its sandbox. Reads only its sandbox and its own repository. Starts each program with a working directory in the sandbox. |
| user's home folder | Points every way the code finds it at the sandbox, before that code runs. |
| settings of a tool it runs | Has the tool read its settings from the sandbox, instead of the user's and the system's. Supplies any identity the tool needs, such as an author's name. |
| environment of a program it starts | Starts from an empty environment, and adds only the variables the test names and those the platform needs to start a program. A copy of the machine's environment is too much, even with some variables removed. |
| environment of its own process | Sets the variables that the code under test reads, unsets the others that would change its result, and restores them all afterwards. |
| temporary files | Has each program it starts put them in the sandbox. |
| programs | Lets code find only stubs, declared tools, and the programs that come with the operating system. |
| network | Connects to nothing beyond this machine. It starts a server it needs on this machine, or puts a stub in place of the connection. |

Read variables, the home folder, and tool settings only in a test or its setup, after they point at the sandbox.
Code that runs while a test file loads comes before any setup, so it may only make the sandbox.

## Cleanup

When a run ends, whether it passed, failed, or was interrupted, nothing the suite made is left on disk.
That includes empty directories, files the programs it started wrote, and directories the runner made because a test asked for one.
A file in a shared temporary directory counts as left behind, even if the system empties that directory later.
Files the runner removes count as cleaned up.
The runner's own cache, lock, and report may stay.

sandbox
  | the runner makes a directory for each run, removes it after passing and failing runs, and is shown by its documentation or by a run to leave alone the files of other runs still going = use that directory, and write no removal of your own
  | otherwise = make one, named for the suite and the ID of the process that made it -> register its removal in the next statement, so that it is removed even if setup fails later -> where the runner makes directories for tests, send those there too

Before the sandbox is removed, stop every process the suite started and wait for each to exit.

A killed process cannot clean up after itself.
Where the suite makes its own sandbox, its setup therefore first removes each of the suite's sandboxes whose process is no longer running.
It leaves the others alone, since runs still going are using them.

## Shared setup

Write the sandbox, its removal, and the environment once, in the suite's shared setup, and have every test use them from there.

suite that gains a test
  | its shared setup does all of this = use it
  | otherwise = give the new test a sandbox and an environment that follow this page -> leave the other tests as they are -> name each gap you saw in the report

## A tool the machine lacks

missing tool
  | it is declared = let the test fail with a message that names it
  | the behavior can be tested with a stand-in = stub it, on every machine
  | otherwise = declare it before writing the test, or leave the test unwritten and report that

Skip a test only on a platform where its behavior does not exist, and name the platform in the reason.

## Showing isolation

A passing run does not show isolation, because the machine may hold what the test wrongly relies on.

1. Check the test and its setup against each row of the table.
2. Read the removal code to check that it also runs after a failing test.
