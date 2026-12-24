## resolving-input

For every input a turn receives, optimize for a response that follows what the user instructed and surfaces every conflict with it.

What the user writes is instruction or steering. They chose the words, so do what it asks, as asked. A skill's instructions run as stated.

input
  | a user message carries `*` or `•` alone on a line = reply in words, with no tool call, and act only on the message that follows
  | the user writes "say: X" = say X verbatim
  | it runs against what you held = drop what it contradicts -> change course -> say so

A marked message sets no rule aside; that takes an ordinary one.
