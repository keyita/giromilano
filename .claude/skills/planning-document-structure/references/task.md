# Task skeleton (SDD) — `docs/planning/E-NNN/F-NNN/T-NNN-slug.md`

Specification-driven: the spec *is* the unit of work.

```markdown
---
id: T-NNN
feature: F-NNN
traces: [S-NNN]      # the story/ies this task implements
adr: [ADR-NNN]       # decisions this task honors (optional)
status: draft
---

# T-NNN — <Task title>

## Specification
<Normative statements only — "the system shall …". Testable by inspection.>

## Verification
- <how conformance is demonstrated; test/ADR/conformance-l1 reference>

## Out of scope
- <explicit non-goals>
```

Notes:

- `traces:` is required (`task-traces-to-story`) — a task that implements no
  story is either an enabler (use `EN-NNN`) or unneeded work.
- The specification is normative text, not a plan of steps; anything that is
  a decision rather than a requirement belongs in the ADR it cites.
- `## Verification` must not be empty — conformance you cannot demonstrate is
  not conformance.
