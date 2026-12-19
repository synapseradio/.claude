# `answer_missing`

`worker` names a researcher that has stored no answer yet.

```text
reader
  | a worker = wait for the coordinator's message that the answer is in
  | otherwise = read the answer once `status` shows it under `questions`
```
