# Roadmap rows (not a template)

`docs/ROADMAP.md` already exists and stays the single rollup source of truth —
it is never generated from a skeleton. The one rule this adds:

> Every 🟡/🔴 roadmap row that gains planning depth names its epic (`E-NNN`).

That extends roadmap-row citation downward: the row links to the epic that
delivers it, the epic's `- **Roadmap row:**` header links back up. A roadmap
row with planning documents but no epic reference is a `roadmap-row-cited`
violation (warn).

Rollup rules (the roadmap's own discipline, restated):

- The emoji (🟢/🟡/🔴) is the rollup vocabulary — the per-document lifecycle
  word lives in each planning doc's frontmatter, never in the roadmap.
- Status changes in the roadmap follow recorded facts (merged work, accepted
  decisions), the same as anywhere else.
