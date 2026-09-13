# Establishing Context

Build the shared language a task needs, and land it as durable knowledge —
a glossary, a conventions doc, a steering file — instead of repeating the
same explanations in every prompt. Context engineering is moving facts from
prompt-repetition into knowledge the agents share.

## When to use

Planning starts on work whose vocabulary is not yet shared: domain terms
with precise meanings, project-specific conventions, naming schemes,
established metaphors. If two agents would use the same word for different
things (or different words for the same thing), establish context first.

Not for: universally-known vocabulary (git, HTTP), or one-off terms that
appear in exactly one task and die with it.

## Workflow

1. **Collect the terms actually in play** — from the grilled requirements,
   the codebase, the team's usage. Don't write a dictionary; write the
   glossary *this work* needs.
2. **Define each term in one sentence** — precise enough that a reader can
   decide boundary cases. If a definition needs a paragraph, the term is
   really two terms.
3. **Name the conventions** — where code goes, how it's named, what the
   project does by default. Conventions are decisions made once.
4. **Land it where it persists**:
   - durable, always-relevant → steering (inclusion: always)
   - referenced on demand → knowledge pack
   - task-local → the spec's shared-context section
5. **Reference, don't restate** — later documents cite the glossary rather
   than re-explaining. One home per fact.

## Principles

- **Knowledge, not prompt-repetition.** A fact explained in three prompts is
  context debt; written down once, it's an asset.
- **Precise beats comprehensive.** Ten terms with sharp definitions beat
  fifty vague ones.
- **Boundary cases are the test.** A definition earns its place when it
  lets a reader classify a case the definition's author never saw.
- **Contexts decay.** When a term's meaning shifts (refactor, pivot),
  update the glossary in the same change — stale shared language is worse
  than none.

## Anti-patterns

- **The omniscient glossary**: defining everything the domain could ever
  mean. It won't be read, so it won't be shared.
- **Definitions by synonym** ("a foo is a bar"): two unknowns per unknown.
- **Context hoarding**: knowledge kept in the author's head or chat
  history, re-typed into prompts forever.
- **One glossary to rule them all**: different tasks need different slices;
  scope the glossary to the work, link outward for the rest.
