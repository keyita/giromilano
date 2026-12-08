# Epic skeleton — `docs/planning/E-NNN-slug.md`

```markdown
---
id: E-NNN
status: draft        # draft | accepted | in-progress | done | dropped
owner: <agent-or-human>
---

# E-NNN — <Epic title>

- **Status:** Accepted (YYYY-MM-DD, source: <review/ADR/roadmap row>)
- **Roadmap row:** docs/ROADMAP.md §<section> — the row this epic delivers
- **Outcome:** <one sentence, user/business visible>

## Narrative
<2–5 sentences. Problem, who it hurts, what changes when done.>

## Features
- F-NNN — <title> (🟡)

## Exit criteria
- <checkable statement>
```

Notes:

- `Roadmap row:` is what `roadmap-row-cited` reads — every epic names the row
  it delivers.
- `owner:` in frontmatter names the accountable party (agent role or human).
- The features list is a rollup (with the roadmap emoji); the feature files
  themselves carry the detail.
