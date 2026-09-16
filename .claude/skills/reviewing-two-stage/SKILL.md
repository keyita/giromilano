# Reviewing Two Stage

Separate spec compliance from code quality. These are independent concerns —
code can be beautiful but wrong (fails spec), or ugly but correct (passes
spec). Reviewing both simultaneously causes reviewers to conflate them.

## Stage 1: Spec Compliance

**Question: does this implementation satisfy the requirements?**

For each acceptance criterion in the spec/task:

| Criterion | Status | Evidence |
|---|---|---|
| (paste criterion) | ✅ Pass / ❌ Fail / ⚠️ Partial | (file:line or test output) |

Rules:
- Check criteria **literally**. "SHALL include X" means X must be present — not
  something equivalent.
- If a criterion is ambiguous, flag it rather than assuming pass.
- A single ❌ Fail = Stage 1 fails. Implementation must be revised before
  Stage 2. Do not proceed to Stage 2 on a failed Stage 1.

**Stage 1 verdict**: PASS (all criteria met) or FAIL (list failures).

## Stage 2: Code Quality

**Question: is this implementation well-crafted?**

Only runs after Stage 1 passes. Apply these lenses:

| Lens | Check |
|---|---|
| **Tests** | Do tests actually test the behavior? Authentic, not tautological? |
| **Naming** | Clear, consistent, intention-revealing? |
| **Complexity** | Any function >20 lines or >3 levels of nesting? |
| **Duplication** | Rule of three: same logic in 3+ places? |
| **Error handling** | Failure modes handled? Can it fail silently? |
| **Performance** | Obvious N+1, unbounded loops, missing indexes? |
| **Security** | Input validation, injection risks, auth checks? |

Classify findings using the severity scale from `acds.skill.reviewing-deeply`
(P0–P4, Obs, Nit).

**Stage 2 verdict**: ACCEPT (no P0/P1) or REVISE (P0/P1 present).

## Alignment note

Machine-first gates then human review: both stages are agent-executable
analysis whose findings feed a human acceptor (author ≠ acceptor). The agent
reports; it does not merge.
