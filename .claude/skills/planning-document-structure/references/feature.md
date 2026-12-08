# Feature skeleton — `docs/planning/E-NNN/F-NNN-slug.md`

```markdown
---
id: F-NNN
epic: E-NNN
status: draft
---

# F-NNN — <Feature title>

- **Status:** Accepted (YYYY-MM-DD)
- **Epic:** E-NNN — <title>

## User stories
- S-NNN — <title>

## Slices
- SL-NNN — <title> (🟡)

## Acceptance
- <checkable statement per story>
```

Notes:

- `epic:` is exactly one id — `one-epic-per-feature` fails a feature that
  claims none or several.
- The `## Acceptance` section is required (`feature-has-acceptance`), one
  checkable statement per story.
- Stories and slices list here as rollups; their files carry the detail.
