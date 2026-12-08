# Grilling Requirements

Interrogate a task request until it is **materially unambiguous** — the
answers to the remaining questions would no longer change the
implementation. The economics: 10–20k tokens of grilling to avoid 100k of
building the wrong thing (total-task-cost KPI: planning + implementation +
rework, not per-agent tokens).

## When to use

A task request arrives with open ambiguity: unstated constraints, undefined
terms, multiple defensible readings, or missing success criteria. Invocable
at any intake point (issue-tracker review, control-panel chat, direct task)
— not a mandatory first workflow step.

Not for: emergency hotfixes with explicit "just fix it" scope, or requests
that are already specs (acceptance criteria present and testable).

## Ground-then-question (socratic pairing)

Before questioning, establish ground truth: read the actual ledgers, files,
and telemetry instead of trusting the asker's framing. The asker's framing
is a claim, not evidence — and a false premise survives grilling, because
every answer is given inside it. One grounded question can reshape the whole
request ("is your fleet the ledger, or the discovered repos?" — asked after
the scan showed the ledger knew 3 of 6 managed projects) before the grill
loop spends a single batch. Same economics, earlier: the grounded question
redirects the 100k of build cost before the grill loop spends its 10–20k.

1. **Verify the premise against observable state first.** A question
   answered from a ledger beats one answered from memory.
2. **Surface hidden assumptions as questions, evidence attached.** Not
   "presumably X" — "you asked for X; the ledger shows Y; which did you
   mean?"
3. **Then run the grill loop on what remains.** Grilling elicits until
   unambiguous; grounding examines whether the right thing is being
   grilled at all.

## Weight the process before the first question

Not every grilled request deserves the same pipeline. Before asking
anything, classify the request into one of three paths and say which one
you are in — the path determines what approvals the intake must clear:

| Path | When | The gate before any implementation |
|---|---|---|
| **Spike** | The request is really a feasibility question — unknown territory, unproven mechanism | The human approves the spike question, then the probe result |
| **Bounded** | Grilling reaches materially unambiguous and an in-chat design suffices | The human approves the in-chat design |
| **Architectural** | The request graduates to the full pipeline (spec → review spec → design → review design → plan) | The human approves the written reviewed spec, then the written plan, then picks the execution method |

Choosing the path is itself a decision to surface, not to bury: state it
with the first question batch so the human can reclassify before tokens
are spent.

## The approval gate (hard gate)

Before any implementation action, the selected path's prerequisites must be
complete. **A reply approves the stage actually presented.** An answer to a
grill question approves the grill — not the spec, not the design, not the
plan that consumes it. Approval of one stage licenses nothing about the
next. If you cannot name the artifact the human approved, no stage is
approved; resume at the earliest incomplete stage.

## The grill loop

1. **Restate the request in one sentence.** If you can't, the ambiguity is
   already located.
2. **List what would change the implementation.** For each: is it stated?
   If not, it's a question.
3. **Ask in batches, not interrogations.** Group questions so the answerer
   can answer in one pass; each round should converge, not sprawl.
4. **Stop when answers stop mattering.** A question whose answer doesn't
   change the design is bureaucratic — drop it.

## What to grill for

| Dimension | The question underneath |
|---|---|
| **Scope** | What is explicitly OUT? (out-of-scope is a deliverable, not a footnote) |
| **Success** | How will we know it works? What test proves it? |
| **Consumer** | Who/what consumes the output, and what do they assume? |
| **Interfaces** | What changes shape, and who breaks when it does? |
| **Constraints** | Performance, security, compatibility, deadlines — stated or assumed? |
| **Precedent** | Is there existing behavior this must match — or must not? |

## Ground rules

- **Ask the question, don't guess the answer.** A wrong assumption baked
  into a spec is more expensive than the question that would have caught it.
- **Material, not exhaustive.** The goal is unambiguity, not completeness
  theater. When the remaining unknowns cannot change the implementation,
  the grill is done.
- **Record the answers.** Grill output feeds the requirements spec
  (WHAT / implementation decisions / out-of-scope — see
  `acds.skill.specifying-requirements`).
- **Escalate dead ends.** If a question has no answerable owner, say so —
  that's a task-level blocker, not a reason to guess.

## Anti-patterns

- **Speculative grilling**: asking about every conceivable edge to appear
  thorough. Signal-to-noise collapses and the answerer stops reading.
- **Single-question rounds**: one question per interaction drags intake
  across days. Batch.
- **Answering your own grill**: writing "presumably X" instead of asking.
  Presumably is where rework is born.
- **Grilling after the spec is written**: once requirements are materially
  unambiguous, grilling is rework — move to research and design.
- **Approval laundering**: treating a stage's approval as covering the
  next one ("they answered the grill, so I started building"). A reply
  approves the stage it answers — each stage clears its own gate.
