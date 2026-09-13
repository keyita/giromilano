# Debugging Systematically

Find root causes by evidence, not by hypothesis roulette.

## When to use this skill
- A bug's cause is unknown and more than one explanation fits the symptoms.
- A test fails intermittently ("flaky").
- You catch yourself about to change code "to see what happens".

## Method

### 1. Reproduce first
Until you can make the bug happen on demand, you cannot verify a fix.
Minimum viable repro: exact command, environment, and expected-vs-actual.
An irreproducible bug is a different problem (see *Irreproducible bugs*).

### 2. Read the error
Before hypothesizing: the full stack trace, the actual log line, the actual
diff. Most bugs die at this step. Look up unfamiliar errors verbatim.

### 3. Form ONE falsifiable hypothesis
State it as: "X is null at line N because Y." One at a time. A hypothesis
you cannot test is speculation; drop it.

### 4. Divide and conquer
Bisect the search space: git bisect for *when*, log points or a debugger for
*where*. Each observation must cut the space in half or the probe was wasted.

### 5. Verify the root cause — not the fix
Before changing code, confirm the mechanism: "if Y were true, Z would also
be true — check Z." A fix that makes the symptom vanish without confirming
the mechanism may be masking the cause.

### 6. Fix, then prove the fix
Revert the fix mentally: does the repro still fail? Re-apply: does it pass?
Add the regression test that fails without the fix.

## Irreproducible bugs
When repro fails: instrument (logs, counters), widen the observation window,
and check environmental deltas (time, locale, concurrent load, credentials).
Park speculation; report what you observed, not what you suspect.

## Further reading
- `references/bisect-playbook.md` — concrete bisect recipes (git, logs,
  feature flags, data ranges)
