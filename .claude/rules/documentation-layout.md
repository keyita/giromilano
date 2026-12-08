---
always: true
---

# Documentation Layout

Every document has one home. Place it before writing; a doc at the repo root is
unplaceable and leaks into history.

## The map

| Area | Path | Holds | Committed? |
|---|---|---|---|
| Architecture | `docs/architecture.md` | one living architecture doc (arc42/C4-informed): request flow, boundaries, key decisions' rollup | yes |
| Decisions | `docs/adr/NNNN-slug.md` | one ADR per decision (MADR: context, decision, consequences, status) | yes |
| Reviews | `docs/reviews/` | review notes with itemized verdicts + disposition | yes |
| Planning | `docs/planning/` | the E/F/S/T/EN/SL hierarchy — **see `planning-document-structure`**; this steering does not restate it. A feature's requirements are its `F-NNN` acceptance, its design an architect design doc, its tasks `T-NNN` with `traces:` | yes |
| Durable lessons | `docs/lessons.md` | learned patterns worth keeping across sessions; promoted into steering/skills/agent-config when ripe | yes |
| Handover (in-flight task) | `docs/planning/handover/<date>_<slug>/` | a persisted snapshot of an in-flight task's status for handover to another agent/human — the working todo + design notes, committed but task-scoped and disposable once the work lands in the planning hierarchy or merges | yes |
| Ephemeral scratch | `docs/planning/.scratch/<date>_<slug>/` | an agent's working todo/notes while executing | **no (gitignored)** |

## One task model (no parallel spec tree)

Traceable work lives **only** in the planning hierarchy
(`planning-document-structure`). There is no separate `docs/specs/tasks.md`
competing with `T-NNN` — a task is a `T-NNN` with `traces:`. A feature's deep
design, when it needs one, is an architect design doc *inside* the hierarchy,
referenced from its `F-NNN` (an EXTRACTED cross-reference).

## Legacy spec locations are migration inputs, not a home

Pre-ACDS spec directories — `docs/specs/<feature>/` and any harness-native
`.kiro/specs/` — are **migration elements**, not a durable location. Migrate
content of value into the planning hierarchy; drop the rest. **Do not author new
specs there.** Once migrated, the legacy dir is retired.

## Durable vs ephemeral (the rule that prevents root-litter)

- **Ephemeral** working todos/notes → the gitignored scratch dir. Throwaway; a
  retrospective reads them to know what was already done this session, then they
  are discarded with the scratch.
- **Durable** lessons → committed `docs/lessons.md`. Reviewed at session start,
  appended after corrections, and **promoted** (not deleted) into a steering
  rule / skill / agent change when they graduate. Committed so they travel into
  every worktree (clone-and-work) — the parallel-work case where cross-session
  memory matters most.
- **Handover** snapshot → committed `docs/planning/handover/<date>_<slug>/`. A
  **third class**, distinct from both: committed like a lesson (so the next
  operator can read it from a clean clone), but **task-scoped and disposable** —
  not a permanent descriptive doc, not gitignored scratch. It persists an
  in-flight task's status for handover; once the work lands in the planning
  hierarchy or merges, the snapshot is retired. This is where an interrupted
  task's state goes — never `docs/specs/` (legacy) and never the gitignored
  scratch (which no clone carries).

Never a working file at the repo root.

## Picking up an in-flight task

When asked to **"pick up"**, **"resume"**, or **"take over"** a task, search in
this order and read the first hit:

1. `docs/planning/handover/<...>/` — the explicit handover snapshot (strongest
   signal: someone persisted state here precisely for the next operator).
2. `docs/planning/.scratch/<...>/` — this session's own ephemeral todo (only
   present if the same machine/session wrote it; a clone will not carry it).
3. the planning hierarchy (`docs/planning/E-NNN/.../T-NNN`) for a matching task.

A handover snapshot outranks scratch and the hierarchy for "pick up" because it
is the deliberate, committed record of where an interrupted task stands.

## Knowledge-graph affinity (tool-agnostic)

Graph indexers (e.g. graphify) tag each edge EXTRACTED (explicit in a file) or
INFERRED (guessed). Maximize EXTRACTED:

- **One concept per file**, stable paths (don't move a doc's home casually — a
  moved path is a broken graph node and a dead cross-reference).
- **Explicit cross-references**: ADR→ADR, roadmap-row→epic→feature, review→target.
  A link the reader can follow is an EXTRACTED edge; an implied relationship is
  an INFERRED guess.
- **Front-matter the structure** where a doc type carries it (planning docs) so a
  tool keys on fields, not prose.

This serves any graph tool; no tool name is wired into the layout, so switching
indexers needs no doc move.

## Templates (per-topic, best-in-class)

Short skeletons live in `references/` (loaded on demand, not always in context).
Use them so a doc type is consistent across repos and harnesses:

- `references/architecture.md` — arc42/C4-lite skeleton.
- `references/adr.md` — MADR one-decision-per-file.
- `references/review.md` — itemized verdicts + disposition.
- `references/lessons-entry.md` — one durable lesson (pattern, trigger, promoted-to).
- `references/planning-task.md` — the `T-NNN` task skeleton with the `traces:`
  line (the detail `planning-document-structure` validates; carried here so the
  task shape — with its trace line — is consistent everywhere).
- `references/todo-scratch.md` — the lightweight ephemeral checklist (no
  trace-line ceremony — scratch stays simple).

The body above is the always-on map; the templates are the on-demand detail.
Planning-doc internals (frontmatter fields, the E/F/S/T/EN/SL hierarchy) remain
owned by `planning-document-structure`; the `planning-task` template mirrors its
task shape for convenience, it does not redefine it.
