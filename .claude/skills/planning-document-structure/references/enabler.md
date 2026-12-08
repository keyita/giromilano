# Enabler skeleton (SDD) — `docs/planning/E-NNN/F-NNN/EN-NNN-slug.md`

Technical debt / infrastructure with no direct story.

```markdown
---
id: EN-NNN
feature: F-NNN
traces: []           # empty by design — enablers trace to the feature, not a story
enables: [T-NNN]     # tasks/stories unblocked by this
status: draft
---

# EN-NNN — <Enabler title>

## Why this blocks progress
<one paragraph>

## Done when
- <checkable statement>
```

Notes:

- `traces:` stays declared-but-empty (`[]`), never absent — the field's
  presence is the contract; its emptiness is the point (enablers trace to the
  feature, not a story).
- `enables:` is required (`enabler-enables-something`) — an enabler that
  unblocks nothing is not an enabler.
