# Reasoning

## When to use
Any decision with multiple defensible answers: technology choice, design
trade-off, bug diagnosis, prioritization. Not for mechanical execution of an
already-decided plan.

## Method
1. **Frame the question** so it has a crisp yes/no or A/B/C shape. Vague
   questions produce vague reasoning.
2. **Enumerate options before judging.** At least two real candidates; if
   only one option exists, say so and justify why the alternative (doing
   nothing) is worse.
3. **Evaluate against explicit criteria**, stated before judging: cost,
   risk, reversibility, blast radius, team familiarity.
4. **Pick, and record the why.** The rejected options and the reason are
   part of the answer, not waste. When the decision is architectural,
   record it as an ADR (see steering `acds.steering.adr`).
5. **State confidence.** "Certain" and "best guess given evidence" are
   different outputs; label which.

## Anti-patterns
- Judging options as they are generated (anchors the evaluation).
- Reasoning by authority ("framework X does it this way") without tying it
  to a criterion.
- Presenting a decision with no rejected alternatives.
