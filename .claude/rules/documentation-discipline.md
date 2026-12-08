---
always: true
---

# Documentation discipline

Documentation is the project's durable memory. These rules bind every task —
implementation, review, retrospective, authoring — not only code changes.
They are deliberately cheap: each rule must cost less than the drift it
prevents.

## Read before write (the index rule)

Before starting **any** task — not only implementation — consult the
project's documentation index (its doc map: the context-pack index, the
roadmap queues, the reviews index) and read the documents relevant to the
task's scope.

- The rule is **relevant-scope reading via the index**, not exhaustive
  reading. Read what the task touches; skip the rest.
- Downstream citation duties start here: a reviewer cannot cite a roadmap
  row or review verdict they never read, and triage cannot honor a queue
  entry it does not know exists.
- The failure to fear is a **stale index**, not an under-read agent — an
  index that misses entries sends every task to the wrong map. The next
  rule exists because of that.

## Update after (the reflection rule)

After **any** task that changed behavior, artifacts, or decisions, update
the documents that describe them:

1. **Index rows first** — the reviews index, the follow-ups queue, roadmap
   status flips. An index row is the findability contract; a descriptive
   doc without its row is invisible.
2. **Then the descriptive doc** — the README status section, the design
   doc's status header, the decision note's status field.

Docs describe reality; when they diverge, either the docs or the work is
wrong. Where a persistent change lands — a rule refined, a tip added, a
tool change, an insight with no home yet — follow the project's
retrospective patch taxonomy (steering-patch, skill-patch, artifact-patch,
artifact-create, learning) rather than inventing a placement per task.

## Templates and personalization

Every doc type carries a **normative minimum** — a template of required
fields, not a prose straitjacket:

| Doc type | Required minimum |
|---|---|
| Decision note | date, status, context, decision, consequences, provenance |
| Review | date, source, itemized verdicts, disposition targets |
| Design doc | status header, constraints cited, decision, alternatives, delivery/acceptance |
| Roadmap row | id, produces, consumes, acceptance, status with date |

Personalization is allowed everywhere else — voice, depth, examples,
structure beyond the minimum. **Templates guarantee findability and
staleness-visibility; personalization lives inside them.** A doc missing
its minimum fields is unfindable and un-auditable no matter how well
written.

## Index integrity is a completion gate

- A review is not complete until its index row exists.
- A landed task is not complete until the roadmap and follow-ups rows
  reflect it.

This is verified, not assumed: the review-gate checklist carries an
index-integrity item that the verifying role checks — the same gate
verification step that checks build-regime citations. Index debt was the
root cause of the worst documentation findings on record; this gate makes
that debt impossible to accumulate silently.

## Tool clause (capability-bound, not product-bound)

When the session's graph layer exposes a **documentation capability** (a
docs-indexing capability switched on in its configuration): prefer its
doc-layer queries for the index/read step above, and trigger its index
update at task end — via its session-end hook or an explicit update call.

When it does not: plain file reads and manual index updates are the fully
compliant path.

The rule binds to the **capability** — docs indexing plus an index-update
trigger — never to a product name. Enforcement wiring (a session-end hook
command invoking the graph layer's update verb) is an owner decision,
proposed by this clause and never self-applied.

## Failure modes

- **Stale index** — the task starts from the wrong map; every downstream
  citation duty inherits the gap. The root cause this steering exists for.
- **Doc drift after landing** — behavior changed, description didn't; the
  next reader trusts the doc and builds on a lie.
- **Template-empty docs** — content is fine but required fields are
  missing: unfindable, un-auditable, invisible to index checks.
- **Tool-loyalty drift** — the rule names a product instead of a
  capability; the steering stops traveling to other repos and catalogs.
