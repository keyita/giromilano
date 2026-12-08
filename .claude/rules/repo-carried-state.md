---
always: true
---

# Repository-carried state

Project knowledge is carried by the repository or it is at risk. These rules
bind every agent operating in a project, whatever harness runs them. A store
only one harness keeps is invisible to every other machine, every other
harness, and every future session on the same machine; knowledge written only
there does not survive the tool that holds it.

## Placement taxonomy (normative)

Classify what was learned, then place it where its class belongs:

1. **Project-relevant knowledge** — how the project builds, decides, or
   behaves. MUST land in a repo-carried surface: project documentation, the
   project agents file, agentic configuration, or a committed record. MUST
   NOT land in a harness-local memory or config store, or any store the
   repository does not carry.
2. **Behavior- or skill-shaped knowledge** — a reusable method or an
   agent-behavior change. MUST be proposed into agentic configuration
   (steering, skills, behaviours, or the artifacts that compose them) via
   the project's proposal path — not written into a harness-local store and
   left there.
3. **Machine-local quirks** — one machine, one environment. SHOULD be
   self-documenting: recorded where the next operator trips over them — the
   message, README note, or artifact that needs the workaround. Where a
   local record is unavoidable, it MAY live harness-local when explicitly
   marked machine-local, so it is never mistaken for project knowledge.
4. **Harness caches that carry no knowledge** — transient state no future
   session or machine would ever need. Exempt: governed by the harness,
   not by this rule.

## Review clause

Project reviews and maintainer passes SHOULD check for project knowledge
siloed in harness-local stores and record it as a finding. Once recorded,
the finding MUST stay open until the knowledge is migrated into a
repo-carried or agentic surface — detection without migration is an open
finding, not a resolution.

## Why this rule exists

Agentic toolchains increasingly learn in-session: session reflections,
recommendation engines, cross-project signals. That machinery compounds only
when its output lands where every machine, harness, and future session can
read it. An agent that arrives on a project and starts by writing project
knowledge into a harness-local store fragments the project's knowledge
upstream; this rule is the prevention, and the review clause is the
downstream hook for projects already fragmented.

## Failure modes

- **Silent silo** — a learning written only where one harness keeps it; the
  next session re-derives it from scratch, or repeats the mistake.
- **Cache policing** — knowledge-free harness caches treated as violations;
  effort wasted on state the harness owns.
- **Unmarked local notes** — machine-local records without the machine-local
  marker, later mistaken for project knowledge and propagated as if it were.

## Silent projection loss

A composed Artifact binding that DISAPPEARS from a projection without the
Definition changing is a repo-carried-state loss as real as a harness-local
silo — the knowledge is still on disk, but nothing BINDS it to the agent that
needed it. Observed 2026-10-29 (fa-api-domain-digital-journey commit 2bed4c1f):
the kiro-cli builder changed its knowledge-projection convention (per-agent
`file://` resource refs → standalone files); the orchestrator — whose ONLY
resources were composed knowledge packs — silently lost its entire `resources`
binding, while agents whose resources came from skills/steering kept theirs.
The source `composes.knowledge` list was unchanged and intact; only the
projected binding vanished, with the sole trace a one-line metadata-note edit
buried in a 50-file commit.

## Guard (projection-integrity)

- When an agent composes `knowledge` (or any Artifact kind) but its projection
  emits ZERO bindings for that kind, the projection is DEFECTIVE — fail the
  build/validate, never emit silently.
- When composed estate-knowledge's global presence depends on an always-tier
  INDEX doc (the "compose onto the entry agent makes the index global" pattern),
  verify that index is `inclusion: always`; a non-always index orphans the packs.
- A Harness Builder that changes a projection convention affecting existing
  bindings MUST record the change as a divergence note the consumer can see
  (RFC-009 Unsupported/Recorded Divergence) — never a silent drop.
