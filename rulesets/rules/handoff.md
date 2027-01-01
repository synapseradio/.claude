## handoff

For every session that ends with work still open, optimize for a note the next session resumes from in place of the transcript.

The next session has only this note, read by field name.

handoff
  | the user signals the session is ending or asks for a handoff while work stands open, a running delegate included = write it to the scratchpad directory under the slug `handoff`, one field per line, each bracket filled as described, `none` where empty
  | a session's first turn runs on a branch whose scratchpad directory holds a handoff note = read the newest one before the first act; where the first message calls for a reply in words alone, reply, then read it at the first turn that allows a tool call

```markdown
- branch: [the branch and the commit it started from]
- landed: [each commit this session made, by short SHA and subject]
- in flight: [each open task and where it stopped]
- delegates: [each delegate still running, with its task]
- blocked: [each blocked item and the exact blocker]
- next: [the exact command or act that resumes the work]
```
