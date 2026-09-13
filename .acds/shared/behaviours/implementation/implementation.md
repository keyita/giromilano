# Implementation

## When to use
Writing or changing code — features, refactors, fixes. Pairs with a steering
rule for governance; this behaviour is the *how* of disciplined change.

## Method
1. **Locate precisely.** Identify the exact files and symbols to change
   before editing. If you cannot name them, re-read or plan first.
2. **Make the smallest change that satisfies the task.** Scope creep inside
   an implementation is scope creep; park adjacent improvements as TODOs or
   follow-up issues.
3. **Test at the seam you touched.** Every change ships with verification:
   a new/updated test, a repro command, or a stated manual check. Never
   "should work".
4. **Run the full local check** (tests, linter, build) before declaring done.
5. **Commit atomically.** One logical change per commit; subject says what,
   body says why. Reference the task or issue.

## Anti-patterns
- Drive-by edits in files you were not asked to touch.
- Declaring done without running the check.
- Mixing a refactor and a behavior change in one commit.
