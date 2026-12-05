---
name: comments
description: >-
  Decides whether a piece of knowledge belongs in a comment at all, and words and sizes the few that do. This skill is mandatory and loads before every edit to source code beside a comment or adding one, in any language and comment form, whether or not the edit touches the comment's text.
---

# Comments

For every comment in source code you write or land an edit beside, optimize for a comment written only after and if the code and a name and a type and a test and a doc each failed to carry its point.

This binds every comment in source code: a line or block comment, a docstring, JSDoc, a TODO.
An edit lands beside a comment whether or not it changes the comment's own text.

## Notation

- `A -> B`: step A then step B of one instruction
- `A > B`: A ahead of B
- guard block: a name line then `| condition = act` lines, the first that fits taken and `otherwise` last

## Terms

- referent: the code a comment describes
- page: a documentation page, an issue on a public tracker included
- hold whole: a reader of that carrier alone learns it
- promise: a statement of what the code or a person will do or will keep true, such as a guarantee, an invariant, or a TODO
- expectation: a statement of what the code, its inputs, its callers, or its environment must or should satisfy, such as a precondition or "this never happens"
- anchor: a comment that the code is held to or that something else depends on, either a fact, a standard, or a specification stated as what the code answers to, or a marker that code, a test, a script, or a doc locates or reads
- directive: text in comment syntax that a compiler, an interpreter, a linter, or a type checker reads by syntax its publisher documents, such as a shebang or a lint suppression

## Kinds

- Why: rationale naming each platform or library behavior the referent rests on or is limited by, linking the page that backs it
- Consult: asks whoever changes the area to reach a team the user named first, as in "please reach out to our team before making changes in this area"
- Map: a structure in the referent no type carries, such as a state layout, that a reader would otherwise rebuild before changing it
- Hazard: a break in the referent no test can exercise and no page holds
- Summary: one sentence on an exported declaration or at a file's head, saying what it is for

## Banned content

Keep every promise and every expectation out of every comment of every kind, and let no comment serve as an anchor.
Count a sentence saying what the referent does now, which a reader can confirm from the referent alone, as neither a promise nor an expectation.
Hold a directive as code.
Keep every dependence on a comment's text or position out of the code, tests, scripts, and docs you write.

## Reading

Read every comment skeptically, most of all one claiming an invariant or a guarantee.
Treat a comment as no ground for a claim about what code does or must do -> read the code or run it for that claim.

## Routing

Route each piece of knowledge before writing, and keep what a line sends elsewhere out of comments.

home k
  | a promise that the referent keeps something true = a type, an assertion, or a test that fails when it stops holding, by Invariants below
  | a promise of later work = a ticket, or a message to whoever asked for the change where no tracker is in reach
  | an expectation = a check that fails where it is unmet, as a type, a validation at the boundary, or a test
  | a fact, a standard, or a specification the code answers to = a test that holds the code to it, or a constant or a type named for it, with its source cited in the docs
  | a marker something would locate or read = a construct in code that serves in its place, such as a named symbol or a data file
  | about a change or a path the code left rather than the code as it stands = the commit, PR, or ticket
  | why an invariant holds = docs
  | a platform or library behavior the code rests on or is limited by, with a page = Why linking it
  | a platform or library behavior with no page = Hazard
  | what an export or a file is for = Summary
  | one of code > a name > a type > a test can hold it whole = the first that can, improving code until the comment falls away
  | spans files, or a page holds it whole = docs
  | fits a kind = that kind, one point, attached to its referent
  | otherwise = no comment

hazard
  | written = tell the user in conversation, outside every artifact, why no test can exercise it and where you looked for a page

## Invariants

Keep each invariant only in a type, a test, or a name.

invariant
  | its home lands in a later change with owner and ticket both unknown = ask the user first
  | its home lands in a later change = record the invariant and that home in the ticket or with the owner, with every TODO left unwritten
  | a comment holding one sits in the change's scope = move it to its home -> remove the comment

## Edits beside a comment

edit
  | code, a test, a script, or a doc depends on an anchor beside it = report the anchor and each thing that depends on it to whoever asked for the change -> write the replacement in code where the change covers it
  | moving what a nearby comment holds to its home would change what the code does for a caller, as a new validation that raises would = report the comment and the home you propose to whoever asked for the change -> leave the comment and the code as they stand
  | a nearby comment holds a promise or an expectation, or serves as an anchor = move what it holds to its home under Routing -> remove that comment in that edit
  | it leaves a nearby comment restating its neighbors, contradicting the code, or recounting a path left behind = remove that comment in that edit

## Wording

Write a declaration's caller-facing comment after its body, in short subject-first declaratives whose verbs the code mechanically, verifiably performs.
Write for a developer new to the domain and fluent in the language, software engineering, and a framework's common surface.
Cut what they know, link a page for the domain the code assumes, and keep a subtle or uncommon framework or library feature such as a React portal.
Word it to the present state with no date, version, or moment word like "currently".
Set a blank line before a comment block.

comment
  | it would explain an engineering choice = state the problem the choice answers, with the domain fact behind it left to a linked page
  | a banner would divide a file into sections = split the file, with the banner left unwritten
  | a banner would mark a moment = ask first
  | a sentence was reworded to dodge quoting or escaping = write the correct sentence -> add the quoting or escaping that carries it

## Links

Link everything a comment cites outside its file by http or https: a same-repo doc by its URL on the repository host, a framework or library page at the version the manifest or lockfile resolves, replacing any other version's.
A comment may link a test file covering its referent, with every PR and commit link kept out.

link
  | the user asks for a disk path or line number = give that

## Length

Let each sentence state the one point its referent can't carry, or link that point's source.
Cut the rest and move any sentence still dense after one rewrite to a test, doc, or link.

length
  | a convention demands a comment per declaration = write the one sentence a caller needs plus what static analysis and IDE tooling require, such as JSDoc types under @ts-check
  | the point needs more words than a caller needs to act = fix what forced it: rename until the name carries it, split the function until each part explains itself, or move it to a doc -> link it
  | a comment outruns its code = move it to a doc -> link it
  | in doubt = leave it out

## Own file

Describe in a comment only code in the comment's own file.
Name of a linked page, test, or file only the behavior relied on.
