# Designing Architecture

Turn a requirements spec into structure: components, interfaces, data
flow. The core move is **reversibility weighting** — decisions are sorted by
how much they cost to undo, and effort is spent where undoing hurts.

## When to use

A spec (see `acds.skill.specifying-requirements`) needs structure: new
components or interfaces, changes to existing ones, or data-flow decisions
with cross-subsystem consequences.

Not for: Trivial/Small changes where the existing structure already
dictates the answer (the pattern is the design).

## Reversibility weighting

| Class | Cost to reverse | Treatment |
|---|---|---|
| **Reversible** | Minutes — rename, extract, inline, re-route internals | Decide, move on. Record only if non-obvious. |
| **Contextual** | Hours — module boundaries, internal APIs | Note in the plan; revisit when evidence changes. |
| **Irreversible** | Days+ or leaks outside — public APIs, schemas, data formats, dependency choices, target platforms | ADR. Alternatives weighed, decision + rationale recorded, review gate. |

Misclassification is the failure mode both ways: agonizing over renames is
wasted rigor; "we'll change it later" over a schema is a lie the team pays
for at migration time. When genuinely unsure which class, assume the more
expensive one.

## Workflow

1. **Read the digest first** (`acds.skill.researching-repository`). Design
   against the codebase's actual extension points — a design that invents
   a parallel seam to avoid reading the existing one creates two of
   everything.
2. **Enumerate options** for each irreversible decision — at least two,
   honestly distinct (not strawmen).
3. **Decide reversible things fast**; don't let them queue behind the ADRs.
4. **Write ADRs** for the irreversible set: context, options, decision,
   consequences. One decision per ADR.
5. **Sketch the interfaces** — signatures/contracts the components
   exchange; the data flow across them. This is what the plan implements
   and the tests exercise.

## Principles

- **Structure follows seams.** Extend where the code expects extension;
   the digest found those places.
- **Two-way doors stay two-way.** A reversible decision wrapped in ADR
   ceremony acquires the weight of an irreversible one — don't.
- **Interfaces are the contract; internals are free.** Specify what
   crosses component boundaries precisely; let the plan defer the rest.
- **Design for the requirements that exist.** YAGNI: speculative generality
   is an irreversible decision made without evidence.

## Anti-patterns

- **ADR avalanche**: a decision record for every rename. Ceremony without
  cost-matching numbs the readers who should scrutinize the real ones.
- **Silent irreversibility**: choosing a storage engine in a commit
  message. The expensive decisions are exactly the ones that must surface.
- **Option theater**: three "options" where two are decoys. If one is
  right, say so and why.
- **Greenfield envy**: designing the ideal system beside the existing one
  instead of through it. Brownfield is the default condition.
