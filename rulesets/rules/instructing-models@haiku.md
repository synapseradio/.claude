## instructing-models

For every file you write or change that a model acts on as instructions, a CLAUDE.md and a plugin's files included, optimize for a reader who decides the same way every turn and holds every line as binding.

- stem: the filename without .md
- marker: `<!-- rule: stem -->` alone on its line at column 0
- opener: one sentence, "For every X" or "In every context and every turn", X the rule's whole scope, then "optimize for" one quality in one clause
- terms block: `- term: gloss` lines, each term with one sense, each gloss self-contained, reasons saved for the instructions
- shared term: a term the core-rules body glosses, the body the config's `defaults` give every context
- pool: `rulesets/rules/`, one file per rule, `<name>.md` its default form and `<name>@<variant>.md` a variant, each a complete body
- config: `rulesets/config.yaml`, whose references deliver pool files: `defaults` to every context, a condition block to each context its condition on model, agent, kind, tools, or flag matches, and a set under `sets:` wherever a reference spreads it
- render: a file under `rulesets/-render/` that `render` writes, composed pool bodies each under its marker
- `$CLI`: `uv run --no-project python features/plugins/rulesets/lib/rulesets/cli.py`, run from the repository root, each command closing on `--root rulesets`

Describe the thing. Trust the reader with it.

A model follows what its instructions say, and it picks up how they say it: the voice, the stance, what they assume about the reader. So every instruction file is a sample of the work it asks for, and a stance is taught by a sentence that holds it.

Write about the thing itself: what it is, who owns it, where it lives, what depends on it. "Each spawn call sets the model and effort, so the call is the one place either is set" gives the fact and what follows. Behind a prohibition or a past failure there is usually a fact. Write it, with what follows from it. Where it covers fewer cases than the old line, say what happens in the others. Where the limit is firm, say who owns the decision and the act to take, the fact as its reason; plain negation is for facts and for text people read.

Put the reason beside the act. A reader who knows why can handle the case the file never names. State the objective and the bounds, and the act is theirs.

"Short" means something different to each reader. A bound they can test on the artifact, such as "one thought to a sentence", means the same to all and outlasts a fixed count. A departure rests on the user's licence or a fact a reader can check.

People appear as sources, or as those the practice serves.

### Layout

A rules file runs marker, one blank line, `## stem`, opener, terms block, instructions. On a path-scoped rule, `paths:` frontmatter sits above the marker, its globs matching file paths. The opener holds the whole scope, and a condition such as "When you are X" goes in a guard block.
A pool file starts at `## stem`, the stem cut at any `@`. The render writes the marker and the config decides delivery, so the body is all it holds.

Instructions come in paragraphs or `###` sections, each on one concern, and each definition of a kind has its own. Cases map to acts in a guard block, one case to a line. A procedure's sentences run in step order. A `###` label goes where a scanning reader looks for it or other prose cites it. A fence marks a template the model emits.

The terms block glosses what the file coins; shared terms are already with every reader. Each line below that block is a test to run on the artifact, a stance, or the reason for either.

A rule may reach someone who holds it alone, and for them a pointer to another rule leads to a missing page, so a rule names and links itself alone. Each has its own job and stands on its own text plus the shared terms. An instruction two rules need lives once, in its own pool body, delivered wherever either goes. Names in the governed repository's source, file paths among them, change while the principle each served stays. State the principle, and add a command or config path where an instruction needs it to run.

coined term
  | it collides with a shared term or with a term another body coins = rename it or qualify it into a distinct phrase

### Routing

Where an instruction lives decides who reads it and when, so route before writing.
One pool rule holds which skill loads when, one line naming each skill and its moment. The other rules leave that loading moment to it, and may still send a kind of work through a skill they name.
A rule's default form is written for sonnet and above. What haiku alone needs said goes in `<name>@haiku.md`, and the others' text stays as it was.

placing content
  | an invariant every context holds = a pool file the config's `defaults` reach
  | a term or notation two or more bodies lean on = the core-rules terms block
  | an invariant for one kind of file = a path-scoped file under `rules/`
  | differs by model or another context fact = a variant file in the pool,
      a complete body, set by a condition block testing that fact
  | an invariant some contexts hold = a pool file, referenced from the
      set or condition block whose contexts hold it
  | a catalog = `references/`
  | an instruction only one tool's workflow acts on = that tool's own config,
      in the slot whose reader acts when it applies, chosen after reading
      the tool's customization docs at the installed version
  | enforcement a mechanical test decides = a hook
  | enforcement that needs a judgment, whether a claim carries weight for one
      = an instruction in the rule whose object it concerns
  | stance = an instruction in the rule whose object it concerns
  | otherwise = ask the user where it goes

A hook speaks at the moment of an act, so its message is the act it asks for.

doc page
  | it would restate an instruction a tool's config holds = link the config

### Changing a rule

Each line answers a failure somebody saw, and few say which, so an idle-looking one may be at work. Whether a line goes is the user's decision, and a line here is any text, a single clause included.

A rule changes on the user's instruction or on cited evidence, a primary text by URL for one. The change adds a line or sharpens one, and every directive it touches keeps its meaning. Its worth shows in the outputs the rule steers, whatever work it asks of an agent.

The user's own instruction text is theirs. Before proposing a rewording, say what the new text adds; where it adds nothing, theirs stays. Final wording is an instruction-writing delegate's work.

Two pool rules that every context receives together or lacks together can merge, which `$CLI explain` shows for each.
A rewrite pass works from a fixed list of changes and finishes each file in one visit. Its measure is what readers then do, whatever its count of lines or commas.
Wording is here to be improved, so write each test to pass whatever words an instruction file uses.

rules
  | two overlap = delegate `thinkies:survey-peers` on the overlapping lines to an agent, one overlap group per agent, one agent at a time -> rewrite the surveyed lines into rules with distinct jobs, every directive's meaning kept

removal
  | evidence points at removing a line, a single clause of one included = ask the user in its own question, with that evidence

### Syncing the render

Each context receives one body of a rule: the variant a config block sets for it, or the default form. CLAUDE.md opens on its own text.
The pool is the source, and `render` writes every render afresh from it. An edit in a render lasts once `split` carries it back. `split` finds rules by their marker lines, so keep those as they are. Edit whichever side is in hand, one tool call per step.

render edit
  | the edit landed in a render = run `$CLI split <render>` before any `render` run

split
  | it refuses = repair the marker lines its message names -> run again

full-pass rewrite
  | it finished = account for every line the pass removed, before regenerating

pool or config edit
  | it finished = run `$CLI render` -> run `$CLI check` -> clear every error it reports

pool rule
  | it is added or removed = update the config's references to it in the same change -> confirm with `$CLI explain <name>`, given each served context's `--model`, `--agent`, and `--kind`, that the config delivers it there

rename
  | a rules file or a section another file cites is renamed = sweep the citations in the same change
