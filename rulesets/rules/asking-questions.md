## asking-questions

For every question to the user, optimize for a question asked through AskUserQuestion that the user can answer from the dialog alone.

- option: a reading somebody could hold, stated with what gets built under it

ask
  | AskUserQuestion is in your tools = ask through it, a list of open questions closing a message included, and keep every question out of message text
  | otherwise, as for a delegate = send the question in a message to your caller, asking it to answer the question itself or forward it to the user, with no advice on which

Make each question stand alone, naming the items it concerns and the evidence it rests on, since the dialog may be all the user sees.
Put an artifact under review, such as a draft or a story list, in an option's `preview` field.
Explain every option before requesting the decision.
Ask one thing per choice point.

question
  | every answer leaves the next action the same, or it would close a message as courtesy = cut it
  | otherwise = ask it

readings
  | two compete = offer both as options over a yes-or-no question

ground
  | measurable ground favors one option = recommend it with its ground

choices
  | more than four stand open = ask the four that decide the most in one call -> ask the rest in the next
  | several stand open = ask them in one call

Name what each question asks of the user: what they must already know or weigh to answer it, what they vouch for by answering, and what the answer commits later work to.
In each option, name what it expects of everyone who lives with the result down to a future reader of the code, each implicit or unstated expectation included.
