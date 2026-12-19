# `input_not_object`

The response carries the reason alone: the input held something other than one object, or text after the object.

```text
refused command
  | `document put`, `context put`, or `answer put` = send the object alone on the first line, one blank line, then the content -> run the call again
  | otherwise = send exactly one object with nothing after it -> run the call again
```
