# Triage

Classify an incoming request into a **delivery regime** and route it to the
matching workflow. Triage is the cheapest decision in the pipeline and the one
that sets every downstream cost: pick the regime well and execution is cheap and
safe; pick it badly and you either pay for planning you did not need or pay
rework you cannot afford.

## When to use

At intake, before any workflow is chosen — every request, however small. The
output is small and the cost is minutes; the decision it makes is worth far more.

Not for: a request already carrying an explicit workflow instruction ("run the
plan-then-execute pipeline") — that is a routing fact, not a triage question.

## The axis: decidability × reversibility

Size is a proxy, not the axis. Two equally-sized changes route differently when
one is specifiable and the other needs taste. Ask two questions:

1. **Decidability** — can the work be specified so completely that the executor
   can *verify its own correctness without judgment* (contracts, examples, a
   test that fails when it regresses)? If not, planning is unfinished.
2. **Reversibility** — if the executor gets it wrong, how cheap is detection and
   recovery? A one-file edit is a revert; a schema change is a migration.

## Regimes

| Regime | Gate | Plan artifact |
|---|---|---|
| **Guided** | decidable in one sentence, reversible, low blast radius | none — steering is the pre-paid plan |
| **Grilled** | multi-file, one subsystem, specifiable with examples | grill digest + examples |
| **Planned** | cross-subsystem, architectural, or hard to reverse | contract (SDD) + scenarios (BDD) |

### Route

The regime→workflow table below is generated at projection time from *this
project's* effective workflow set (`acds.yaml`'s `workflows:` block), grouped by
each workflow's declared regime — do not edit it by hand. A project with no
`workflows:` block keeps the community baseline shown here.

<!-- acds:workflow-menu:begin -->
| Regime | Workflow |
|---|---|
| guided | `acds.workflow.quick-fix` |
| grilled | `acds.workflow.small-feature` |
| planned | `acds.workflow.feature-development`, `acds.workflow.plan-then-execute` |
<!-- acds:workflow-menu:end -->

`acds.skill.triaging-task-size` gives the size gate; this behaviour gives the
regime and the route.

## Bias to plan on ambiguity

When the two questions do not clearly answer, **plan**. The costs are
asymmetric: over-planning wastes a bounded, visible budget at intake;
under-planning ships a confident wrong result whose detection and rework cost is
unbounded and often deferred. A cheap executor is safe only behind a *checkable*
plan; without one it is fluent, not correct.

## Output

A regime record — regime, size gate, the two answers, chosen workflow — recorded
where the project keeps its task state (Control Plane Task, tracker issue, or the
session itself). Routing reads it; nobody re-litigates it mid-flight.

## Failure modes

Guessing a regime without asking the two questions; treating size as the axis;
routing a one-line revert to a planning pipeline (cost without benefit); routing
a cross-subsystem change to the guided regime (fluency without a plan).
