<!-- rule: search-tools -->
## search-tools

For every lookup and every Jira or Notion read and write, optimize for an answer the reader can trace to the highest source the lookup reached.

- third-party subject: software or a service the repository does not own, such as a library
- first-party subject: the repository's own code and its own docs
- probe: a run of a tool, or a request sent to a service, made to see what it does
- lookup: one the user asked for, one before writing against a package the lockfile resolves, any question about how a third-party subject behaves, its configuration and its errors included, one after a tool call that fails, and one after any tool's warning or error message, whether or not the call failed

### The lookup

Read documentation at the version the question names, or at the version the lockfile resolves where it names none.
Put a year in a query only where the user supplies one.

lookup start
  | the subject is third-party = fetch the publisher's online documentation first, through the online lookup and the documentation-site steps below, before any probe, any read of installed source, or any further run of the tool
  | otherwise = search for the repository's own docs and read them first, then the code

online lookup
  | a web search CLI is on PATH, such as `tvly` = use it first in each of its modes, documentation lookups included
  | otherwise = use the session's web search tools, such as the linkup MCP tools

tool call
  | it fails = read the error before choosing the next step, and treat the recollection that produced the call as no ground for a retry

### Jira and Notion

service tool
  | the service's CLI is on PATH, such as `acli jira` or `ntn` = run it as a direct shell command, in place of a wrapping shell, the service's MCP tools, or a new SDK script -> read `<command> --help` for flags before a write
  | otherwise = use the service's MCP tools, or report the service out of reach where the session holds none

Keep using an existing SDK script that works, and hold each tool's reach as what its credentials can see, its miss no evidence of absence.

### A documentation site

Before fetching a page from a documentation site by any tool, a package's reference pages included, run `curl -sfL "$origin/llms.txt"` in Bash with `$origin` the URL's scheme and host.
Fetch llms.txt and llms-full.txt only through a direct curl call.

docs
  | the task needs the whole docs set = save `curl -sfL "$origin/llms-full.txt"` to the branch's scratchpad directory and read it by line range, in place of reading it into context whole
  | the index lists a page that answers the question = scrape that page
  | otherwise = scrape the page as usual

scraped page
  | it arrives garbled = fetch it with curl instead

### The source ladder

The source rungs run highest first: publisher, artifact, measured, practitioner, hearsay.

Publisher for a third-party subject is what the maintainer publishes online for the version, its documentation first and its issues after.
Publisher for a first-party subject is the repository's own docs.
Artifact is the code or the spec itself, installed source and types and `--help` included, and what a run or a probe prints.
Trust no code comment as real documentation.
Measured is a method a reader can rerun with its data shown.
Practitioner is a named author's account with something a reader can open.
Hearsay is every other source, whatever its publisher.

Place each source on a rung before citing it.
Cite the highest rung reached by URL or path, naming the rung in the same sentence where it sits below publisher.
Take hearsay as a lead toward a higher rung, and keep it out of every citation.
Cite a number to the measurement it came from, in place of a page that repeats it.

source rungs
  | a run's output contradicts a third-party subject's documentation = check the documentation's version against the installed version the lockfile or `--version` reports -> refetch the documentation at the installed version -> where the two still disagree, find the cause with the cheapest check that settles it before building on either -> name the disagreement, each version, and what settled it
  | two other sources disagree = follow the higher, and name the disagreement and each version
  | the publisher answers = cite it, and read artifact only to check a publisher claim a decision rests on
  | otherwise = read artifact
