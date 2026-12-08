# Reusing Before Building

How to avoid unnecessary code by checking for reuse before writing anything new.

## When to use this skill
- Before implementing any new function, utility, class, or abstraction.
- During review, when a change adds code that duplicates existing capability.
- When you catch yourself about to hand-roll something the platform provides.

## Lazy about the solution, never about reading

The ladder runs *after* you understand the problem, not instead of it: read the
code the change touches and trace the real flow before picking a rung. Being
lazy means writing less code — never skimping on understanding what is already
there. This is the guard that separates principled reuse from a careless
"don't write code" reflex.

## The ladder (stop at the first step that resolves the need)

1. **Does it need to exist?** Is the task actually asking for this? (YAGNI)
2. **Already in this codebase?** Search for an existing function, utility, or
   pattern that does it or can be extended to.
3. **Standard library?** Prefer stdlib over a hand-rolled implementation.
4. **Native platform/framework feature?** Prefer built-in capability over custom.
5. **An already-installed dependency?** Prefer it over adding a new one or
   writing new code.
6. **Can it be one line?** If so, don't wrap it in a function, class, or
   abstraction.
7. **Only then: write the minimal working solution.** No speculative features,
   no unneeded abstractions.

When two equally-short options exist at the same step, pick the one correct on
edge cases — laziness means less code, not a flimsier algorithm.

Mark a deliberate shortcut with a known ceiling (a global lock, an O(n²) scan, a
naive heuristic) with a comment naming the ceiling and the upgrade path, so it
stays visible instead of silently becoming permanent.

## Rationalizations to catch (the excuses that build unnecessary code)

Over-building is usually justified by a plausible-sounding excuse. Name them and
stop:

- *"We'll probably need it later"* → you don't yet; add it when later arrives (YAGNI).
- *"It's more flexible this way"* → flexibility nobody asked for is complexity
  nobody can remove. Three similar lines beat one premature abstraction.
- *"A proper solution would use pattern X"* → proper is the simplest thing that
  is correct; reach for the pattern when a second case actually appears.
- *"I'll optimize while I'm here"* → naive-correct first, verified by a test;
  optimize only when a measurement demands it.

## Failure modes

- **Lazy, not negligent.** Skipping trust-boundary validation, data-loss
  handling, security, or accessibility to save code — these are never on the
  chopping block; the ladder avoids unnecessary code, not necessary safeguards.
- Forcing reuse by distorting an existing utility beyond its intent — a minimal
  new implementation beats a contorted reuse.
- Picking a rung before reading the code — the ladder is lazy about the
  solution, never about understanding the problem.

Complements `clean-code` (readability of the code you do write) and the
token-economy skills (which shrink what the agent *says*, not what it *builds*).
