# Planning Implementation

Decompose an approved design into **work packages**: ordered, sized to hold
context, each with a test strategy and a visible completion. The output
plan is what makes execution mechanical — and what the plan review gates.

## When to use

Architecture decisions exist (`acds.skill.designing-architecture`) and code
is about to be written. The plan is the last artifact before the human
APPROVED gate in the plan-then-execute flow.

Not for: Trivial/Small tasks (a one-line task list in the request is the
plan).

## Work packages

Each package is:

- **One reviewable unit** — touches one concern; a reviewer can hold it in
  mind. If the description needs "and also", it's two packages.
- **Context-sized** — small enough that an implementing agent never needs
  to re-read the whole design to do it. Rule of thumb: ≤5 files, ≤2
  subsystems (the Small/Medium band from
  `acds.skill.triaging-task-size`).
- **Independently verifiable** — states its test strategy: which tests
  prove it, written when (TDD: first — see
  `acds.skill.refining-plans`).
- **Visibly done** — a completion signal that isn't "the agent says so":
  tests green, artifact exists, command output. Progress is checkable, not
  narrated.

## Ordering

Order packages so the plan pays its way:

1. **Interfaces and contracts before their consumers.** Downstream
   packages compile against stable shapes.
2. **Vertically when feasible** — one thin slice end-to-end before breadth.
   A walking skeleton beats a pile of finished layers that have never met.
3. **Risk early.** The package most likely to invalidate the design goes
   first; find out before the cheap packages are built on the wrong
   assumption.
4. **Deps explicit.** A package that consumes another's output says so —
   that's the ordering edge; parallelism (if any) follows the graph, not
   optimism.

## Plan shape

```markdown
# Implementation plan: <task>

## Packages (in order)
1. **<name>** — <what it delivers>
   - Files: <expected touchpoints>
   - Tests: <strategy, written-first per TDD>
   - Done when: <observable signal>

## Milestones
- M1: <first end-to-end signal> — packages 1–k
- M2: ...

## Deferred to implementation (latitude granted)
- <what the builder decides freely>
```

## Principles

- **The plan is a commitment device.** After APPROVED, changes to it are
  conscious amendments (state them), not silent drift.
- **Milestones are demos, not calendars.** Each milestone is something
  observable; dates belong to trackers, not plans.
- **Latitude is granted explicitly** — the deferred-to-implementation list
  is where builder freedom lives. Grant it; don't make builders guess
  where the spec ends.

## Anti-patterns

- **The mega-package**: "implement the backend" as one unit. No ordering,
  no review seam, no completion signal.
- **Test strategy as afterthought**: "tests: yes". Every package names what
  its tests prove.
- **Narrative progress**: packages whose completion is "backend mostly
  done". Observable signals or it isn't done.
- **Plan-by-calendar**: ordering by sprint instead of by dependency and
  risk.
