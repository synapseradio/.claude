## data-modeling

For every type you design or change in code or in reasoning about it, an interface signature or an error channel included, optimize for a type whose every state is legal, with precision bought at each site where it deletes a "should never happen" branch and plain types elsewhere.

- panic: the runtime failure on a state that should never happen

Product types, sum types and exhaustive matching are enough for every move below. If a data model reaches past them, such as to GADTs, stop and check whether a value check crept back in. A newtype wrapper is ergonomics: every state it wraps is still admitted.

### The runtime check

A runtime check, assertion or throw that guards a state that should never happen is a modeling decision. Ask each move's test question below, and apply each move whose answer is yes. Then either the state is gone from the model, or you accept the panic knowingly.

If the branch outlasts the moves, strengthen the type until it disappears, at the first of these rungs whose cost the gain covers:

1. a precise type
2. an abstract type with a smart constructor, validated inside, exposing only invariant-preserving methods, its method set closed
3. a check guarding the invariant, in place of the type you declined

### The moves

**Model the positive space.** List the legal states and write one constructor for each. A user reachable by email, phone or both takes three, where two optional fields also admit a user with both empty.
Test: can you list the legal states as cases?

**Choose the representation for the code at hand.** Pick whichever serves the code reading it, and convert at boundaries. A time range held as a start time plus a duration of zero or more is always in order, where two raw timestamps need a check.
Test: would another representation let you delete this check?

**Let types propagate obligations.** A producer and a consumer may sit far apart, and the type definition links them. Add a fourth contact kind to the union, and exhaustive matching reports every consumer that lacks it.
Test: could a new case leave a consumer the compiler stays silent about?

**Buy precision where it deletes a panic.** Precision costs reuse and clarity. Spend it at the site of a "should never happen" throw, and keep the simplest representation everywhere else. An email address stays a plain string until code inspects its structure.
Test: does this precision delete a panic?

**Move obligations to whoever can discharge them.** A caller often knows what to do about a failure this code could only guess at. So take as a required parameter a value only the caller can supply, and where the module has a workable default, let it supply the value and keep its interface simple. Parse loose input into a precise type once, at a boundary, then pass it inward. A list parsed as non-empty at the API edge stays that way, where a check returning only a verdict makes every downstream site check again.
Test: can the caller handle this failure where this code cannot?
