# Triaging Task Size

Determine the correct size gate for a task before any implementation begins.
Complete the view first — premature classification leads to under-scoped work
that derails mid-implementation.

## Complete the view first

**Never classify a task as Trivial or Small without first confirming the full
scope.** A task that looks trivial from the description may touch multiple
subsystems once you read the code. The cost of under-classification (rework,
context loss, incomplete specs) far exceeds the cost of spending two minutes
reading files.

Before classifying, you MUST be able to answer YES to all of:

1. **Affected files identified** — you have read (or at minimum listed) all
   files that will change.
2. **Dependencies traced** — you know what calls/imports/references the
   affected code.
3. **Test surface known** — you know which tests exist and which need creation.
4. **Design decisions surfaced** — you can state whether new design choices are
   needed or existing patterns suffice.

If ANY answer is "I don't know yet" → **stop**. Gather more information before
classifying.

How: read the entry point → trace imports/callers (grep usages) → check test
coverage → count affected files and subsystems → identify whether new
interfaces/schemas/patterns are needed.

## Classification signals

| Size | Files | Subsystems | Design decisions | Duration |
|---|---|---|---|---|
| **Trivial** | 1 | 0 (same file) | None | < 5 min |
| **Small** | 1–2 | 1 | None (follow existing pattern) | 5–30 min |
| **Medium** | 3–5 | 1 | Minor (within subsystem) | 30 min – 2 hr |
| **Large** | 6+ | 2+ | Significant (new interfaces, cross-cutting) | 2+ hr |
| **Architectural** | Many | 3+ | Fundamental (schema, pipeline, new target) | Days |

## Heuristic

Ask: **"Could another agent implement this from the commit message alone?"**

- Yes, trivially → **Trivial**
- Yes, with a couple of pointers → **Small**
- Needs a plan → **Medium**+
- Needs a spec and review gates → **Large**/Architectural

Size gates are warnings, not blockers: a justified Large task proceeds; an
unjustified one gets split or specified first. The classification and its
signals are stated to the user — the gate is transparent, never silent.
