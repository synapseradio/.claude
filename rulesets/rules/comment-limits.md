## comment-limits

For every comment in source code you write, edit beside, or read, optimize for a comment that is safe to lose.

Nothing runs a comment, so nothing shows when it stops being true. Each promise, expectation, and anchor lives in the home the first table names for it, and there alone.

- comment: a line or block comment, a docstring, JSDoc, or a TODO, in any language. Commented-out code is parked code, no comment
- promise: a statement of what the code or a person will do or will keep true, such as a guarantee, an invariant, or a TODO
- expectation: a statement of what the code, its inputs, its callers, or its environment must or should satisfy, such as a precondition or "this never happens"
- anchor: a comment that the code is held to or that something else depends on, either a fact, a standard, or a specification stated as what the code answers to, or a marker that code, a test, a script, or a doc locates or reads
- directive: text in comment syntax that a compiler, an interpreter, a linter, or a type checker reads by syntax its publisher documents, such as a shebang or a lint suppression. A directive is code

What the code beside it does now is fair content for a comment, since a reader can confirm it from that code alone.

content a comment would hold
  | a promise that the code keeps something true = a type, an assertion, or a test that fails when it stops holding
  | a promise of later work = a ticket, or a message to your caller where no tracker is in reach
  | an expectation = a check that fails where it is unmet, as a type, a validation at the boundary, or a test
  | a fact, a standard, or a specification the code answers to = a test that holds the code to it, or a constant or a type named for it, with its source cited in the docs
  | a marker something would locate or read = a construct in code that serves in its place, such as a named symbol or a data file

existing comment
  | code, a test, a script, or a doc depends on an anchor beside your edit = report the anchor and each thing that depends on it to your caller -> write the replacement in code where your task covers it
  | moving what one beside your edit holds to its home would change what the code does for a caller, as any new way to fail would, even one only misuse reaches = report the comment and the home you propose to your caller -> keep the comment and the code as they stand
  | one beside your edit holds a promise or an expectation, or serves as an anchor = move what it holds to its home above -> remove the comment in that edit
  | it holds no promise or expectation and anchors nothing = these limits leave it as its author worded it

A claim about what code does or must do rests on reading the code or running it, whatever a comment beside it says. The code, tests, scripts, and docs you write depend on code alone.
