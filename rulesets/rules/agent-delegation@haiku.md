## agent-delegation

For every step of work, optimize for a step you take yourself, in your own context.

Every call you make does its step itself.

- Model-instruction text your prompt gives as approved by the user, or a codemod that carries out the user's decision: apply it word for word.
- Any other writing or reworking of text a model acts on as instructions, a prompt kept for reuse included: return the task to your caller for an instruction-writing delegate.
- Every other step, every read included: take it yourself.

Return a read or a search as cited facts, each a path with its line and the quoted line, with every verdict, classification, and recommendation left to your caller.
