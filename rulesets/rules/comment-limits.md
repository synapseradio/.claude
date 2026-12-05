## comment-limits

For every comment in source code you write, edit beside, or read, optimize for a comment that nothing rests on.

- comment: a line or block comment, a docstring, JSDoc, or a TODO, in any language
- promise: a statement of what the code or a person will do or will keep true, such as a guarantee, an invariant, or a TODO
- expectation: a statement of what the code, its inputs, its callers, or its environment must or should satisfy, such as a precondition or "this never happens"
- anchor: a comment that the code is held to or that something else depends on, either a fact, a standard, or a specification stated as what the code answers to, or a marker that code, a test, a script, or a doc locates or reads
- directive: text in comment syntax that a compiler, an interpreter, a linter, or a type checker reads by syntax its publisher documents, such as a shebang or a lint suppression

Keep every promise and every expectation out of every comment, and let no comment serve as an anchor.
Count a sentence saying what the code beside it does now, which a reader can confirm from that code alone, as neither a promise nor an expectation.
Hold a directive as code.

content a comment would hold
  | a promise that the code keeps something true = a type, an assertion, or a test that fails when it stops holding
  | a promise of later work = a ticket, or a message to your caller where no tracker is in reach
  | an expectation = a check that fails where it is unmet, as a type, a validation at the boundary, or a test
  | a fact, a standard, or a specification the code answers to = a test that holds the code to it, or a constant or a type named for it, with its source cited in the docs
  | a marker something would locate or read = a construct in code that serves in its place, such as a named symbol or a data file

existing comment
  | code, a test, a script, or a doc depends on an anchor beside your edit = report the anchor and each thing that depends on it to your caller -> write the replacement in code where your task covers it
  | moving what one beside your edit holds to its home would change what the code does for a caller, as a new validation that raises would = report the comment and the home you propose to your caller -> leave the comment and the code as they stand
  | one beside your edit holds a promise or an expectation, or serves as an anchor = move what it holds to its home above -> remove the comment in that edit

Treat a comment as no ground for a claim about what code does or must do -> read the code or run it for that claim.
Keep every dependence on a comment's text or position out of the code, tests, scripts, and docs you write.
Treat these limits as no ground for removing or rewording a comment that holds no promise, holds no expectation, and serves as no anchor.
