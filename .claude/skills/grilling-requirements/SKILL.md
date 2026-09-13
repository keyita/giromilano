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
