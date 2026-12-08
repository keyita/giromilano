# Specifying Requirements

Write the WHAT, and split it three ways: **requirements** (the contract),
**implementation decisions** (explicitly deferred to the builder), and
**out-of-scope** (explicitly not being done). The split is the discipline —
a spec that mixes them forces builders to guess scope and reviewers to
review prose instead of criteria.

## When to use

A grilled request graduates to an implementable spec: the ambiguities are
resolved, and the task is Medium+ (per `acds.skill.triaging-task-size`) or
carries real rework risk. Output feeds the architecture design
(`acds.skill.designing-architecture`) and the implementation plan.

Not for: Trivial/Small tasks where the request *is* the spec.

## The three sections

### 1. Requirements (the contract)

Each one:

- **Testable as written.** If you can't say how to verify it, it's a wish,
  not a requirement. "Fast" → "p95 under 200ms under load profile X."
- **Single normative force.** SHALL for the contract; SHOULD for strong
  preference with escape hatch; MAY for genuine latitude. Never mix.
- **No mechanism.** "The system SHALL persist the cart" — not "using
  Redis" (that's a decision, section 2's business).

### 2. Implementation decisions

What is *decided* vs *deferred*, stated explicitly:

- **Decided** (with rationale): the constraints a builder must honor —
  language, library, integration boundaries, conventions.
- **Deferred**: everything else, with the boundaries of the latitude
  ("naming is free; adding a dependency is not").

### 3. Out of scope

The negative space, stated as first-class content. Every scope conversation
the grill surfaced that ends in "not now" lands here — so it can be found,
not re-litigated. Out-of-scope is a deliverable, not a footnote.

## Workflow

1. Start from the grill output (`acds.skill.grilling-requirements`) and the
   research digest (`acds.skill.researching-repository`).
2. Write requirements as acceptance criteria — the literal checks a
   reviewer (or two-stage review, `acds.skill.reviewing-two-stage`) will
   run.
3. Split decisions into decided/deferred; say why for each decided one.
4. Write out-of-scope from the grill's dead ends.
5. **Ambiguity check**: for each requirement, can two reasonable readers
   implement it differently? If yes, it's not done.
6. **Present the spec as its own approval stage.** A reply that answered
   the grill approved the grill; the spec is a new artifact and clears its
   own gate. Approval of the spec licenses the design conversation —
   nothing further. When approval arrives with change requests, resume at
   the earliest incomplete stage (back to the grill for the reopened
   questions, then here), not at whichever stage is convenient.

## Anti-patterns

- **Spec-as-design**: dictating internals. When the spec fixes the
  mechanism, the builder owns nothing and the spec owns the bugs.
- **Silent scope**: anything the spec doesn't mention is implicitly
  in-scope for someone ambitious. Out-of-scope exists to close that door.
- **Unverifiable adjectives**: "robust", "clean", "user-friendly". Replace
  with the observation that would prove them.
- **Decision burial**: one decided constraint hidden mid-paragraph in the
  requirements. If it constrains, it stands in the decisions section.
- **Approval laundering**: treating an earlier stage's approval as covering
  this one ("the requirements were settled in chat, so the spec is
  approved"). A reply approves the stage actually presented — the spec is
  approved when the human approves the spec.
