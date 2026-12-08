# Planning Document Structure

Structure planning documents as a checkable hierarchy: roadmap row → epic →
feature → story / task / enabler → slice. Every level carries a small
machine-readable frontmatter block so traceability is verifiable, not vibes.

## When to use this skill

- You are about to create an epic, feature, story, task, enabler, or slice
  document (skeletons in `references/`).
- A roadmap row is gaining planning depth — it must name its epic.
- You are verifying a planning document set (the checker below).

## The hierarchy

| Level | File | Parent field | Says |
|---|---|---|---|
| Roadmap row | `docs/ROADMAP.md` (already exists — never templated) | — | the rollup source of truth |
| Epic | `docs/planning/E-NNN-slug.md` | `Roadmap row:` header line | user/business outcome |
| Feature | `docs/planning/E-NNN/F-NNN-slug.md` | `epic:` | a slice of the outcome, with acceptance |
| Story | `docs/planning/E-NNN/F-NNN/S-NNN-slug.md` | `feature:` | who wants what, and why |
| Task (SDD) | `docs/planning/E-NNN/F-NNN/T-NNN-slug.md` | `feature:` + `traces:` stories | the specification *is* the unit of work |
| Enabler (SDD) | `docs/planning/E-NNN/F-NNN/EN-NNN-slug.md` | `feature:` + empty `traces:` + `enables:` | unblocks work, no direct story |
| Slice | `docs/planning/E-NNN/F-NNN/SL-NNN-slug.md` | `feature:` | a vertical, demoable increment |

IDs are globally unique flat strings (`E-001`, `F-012`, `T-007`) so
cross-references survive directory moves. Epic-scoped children nest under the
epic's directory.

## Frontmatter — planning docs only

Planning docs carry YAML frontmatter (`id`, `status`, parent fields,
`traces`/`enables`); everything human-facing keeps the repo's bold-key header
lines (`- **Status:** Accepted (YYYY-MM-DD, source)`, `- **Roadmap row:** …`).
This deviation is deliberate: header lines are unparseable for traceability
checks, so the machine reads the frontmatter and humans read the headers.
Do **not** generalize this to ADRs or review notes — those stay frontmatter-free
by convention.

Status vocabulary: the emoji (🟢/🟡/🔴) stays the **roadmap rollup** vocabulary;
the frontmatter `status:` word (`draft | accepted | in-progress | done |
dropped`) is the per-document lifecycle the checker reads.

## Produce / verify split

| Level | architect produces | project-manager maintains / verifies |
|---|---|---|
| Roadmap row | proposes the row + its E-NNN link | status rollup, de-staling, session cadence |
| Epic | drafts narrative, exit criteria | status word, feature list vs exit criteria |
| Feature | drafts acceptance, story decomposition | one-epic-per-feature, acceptance presence |
| Story | drafts G/WT criteria | acceptance survives scope edits |
| Task (SDD) | authors the specification | `task-traces-to-story`, non-empty verification |
| Enabler (SDD) | authors why/what | `enabler-enables-something`, `traces` empty-but-declared |
| Slice | defines demo path | `slice-has-acceptance`, session mapping current |

`acds.policy.planning-traceability` carries the checks as constraints; this
skill carries the skeletons and the checker that enforces them.

## Checking

Run the checker from the repo root:

```sh
sh references/check-structure.sh
```

Exit 0 = clean. Otherwise violations are listed with their check ids. The
checker needs only POSIX sh + grep/sed/awk — no dependencies. New planning
docs go through the checker before their first commit and whenever their
frontmatter changes.

## References

- `references/roadmap.md` — the roadmap-row rule (not a full template; the
  roadmap file already exists)
- `references/epic.md` · `references/feature.md` · `references/story.md` ·
  `references/task.md` · `references/enabler.md` · `references/slice.md` —
  the six document skeletons
- `references/check-structure.sh` — frontmatter parse + glob walk; the
  enforceable half of the checks block
