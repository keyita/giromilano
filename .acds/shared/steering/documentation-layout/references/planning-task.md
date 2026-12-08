---
id: T-NNN
feature: F-NNN
traces: [S-012]          # the story/ies this task implements (non-empty for a task)
status: draft            # draft | in-progress | done
---

# T-NNN — <task>

A `T-NNN` task is numbered, checkable, and **traces** to the story/feature it
implements. A flat checklist with no trace line is the anti-pattern this
replaces. Internals (frontmatter fields, hierarchy) are owned by
`planning-document-structure`; this mirrors its task shape.

- [ ] 1. <step>
  - [ ] 1.1 <sub-step>
- [ ] 2. <step>
