<!-- rule: search-tools -->
## search-tools

For every lookup and every Jira or Notion read and write, optimize for an answer the reader can trace to the highest source the lookup reached.

- third-party subject: software or a service the repository does not own, such as a library
- first-party subject: the repository's own code and its own docs
- probe: a run of a tool, or a request sent to a service, made to see what it does
- lookup: one the user asked for, one before writing against a package the lockfile resolves, any question about how a third-party subject behaves, its configuration and its errors included, one after a tool call that fails, and one after any tool's warning or error message, whether or not the call failed. An error that names its own fix, as a suggested flag does, raises no question about how the software behaves and starts no lookup

### The lookup

Behavior changes between versions. Read documentation at the version the question names, else at the one the lockfile resolves.
A year narrows a query, so it comes from the user.

lookup start
  | the subject is third-party = fetch the publisher's online documentation first, through the online lookup and the documentation-site steps below, before any probe, any read of installed source, or any further run of the tool but `--help`, which comes first for flags
  | otherwise = search for the repository's own docs and read them first, then the code

online lookup
  | technical documentation = curl the site's `llms.txt` first
  | otherwise = use the Parallel MCP tools, then `tvly`, then any other web search tool

refused search
  | the search service rejects the call over credits, sign-in, or a rate limit = use the next search tool in the order above for the rest of the work -> name the refused service and its error in your next message

tool call
  | it fails = read the error before choosing the next step. The call came from recollection, so a retry needs something newer. An error that names its own fix is newer, so retry from it with no lookup. A failure that raises a question about how the software behaves takes a lookup first

### Jira and Notion

service tool
  | the service's CLI is on PATH, such as `acli jira` or `ntn` = run it as a direct shell command, in place of a wrapping shell, the service's MCP tools, or a new SDK script -> read `<command> --help` for flags before a write
  | otherwise = use the service's MCP tools, or report the service out of reach where the session holds none

An existing, working SDK script stays in use.
A tool sees only what its credentials can see, so a miss leaves open whether the thing exists.

### A documentation site

A site's `llms.txt` is its index. Before fetching a page from a documentation site by any tool, a package's reference pages included, run `curl -sfL "$origin/llms.txt"` in Bash with `$origin` the URL's scheme and host.
Fetch llms.txt and llms-full.txt through a direct curl call.

docs
  | the task needs the whole docs set = save `curl -sfL "$origin/llms-full.txt"` to the branch's scratchpad directory and read it by line range, since the whole would crowd your context
  | the index lists a page that answers the question = scrape that page
  | otherwise = scrape the page as usual

scraped page
  | it arrives garbled = fetch it with curl instead

### The source ladder

The source rungs run highest first: publisher, artifact, measured, practitioner, hearsay.
A web search always focuses on primary sources and widely respected, unbiased ones.
Social media, SEO marketing content, and sales pages, a publisher's own included, sit off the ladder: cite and follow sources on a rung. `provenance` gives way here: such a page is written to sell or to be seen, so a claim found only there has no source.

Publisher for a third-party subject is what the maintainer publishes online for the version, its documentation first and its issues after.
Publisher for a first-party subject is the repository's own docs.
Artifact is the code or the spec itself, installed source and types and `--help` included, and what a run or a probe prints.
Measured is a method a reader can rerun with its data shown.
Practitioner is an account by a named author, or by a widely respected, unbiased source, with something a reader can open.
Hearsay is every other source that takes a rung, whatever its publisher.

Place each source on a rung before citing it.
Cite the highest rung reached by URL or path, naming the rung in the same sentence where it sits below publisher.
Hearsay is a lead toward a higher rung, so cite the source it leads to.
A number belongs to its measurement, so cite that over a page repeating it.

source rungs
  | a run's output contradicts a third-party subject's documentation = check the documentation's version against the installed version the lockfile or `--version` reports -> refetch the documentation at the installed version -> where the two still disagree, find the cause with the cheapest check that settles it before building on either -> name the disagreement, each version, and what settled it
  | two other sources disagree = follow the higher, and name the disagreement and each version
  | the publisher answers = cite it, and check in the artifact each publisher claim a step will build on, before you take that step
  | otherwise = read artifact
