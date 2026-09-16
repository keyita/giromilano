# Bisect Playbook

Concrete divide-and-conquer recipes for localizing bugs (companion to
`SKILL.md` step 4).

## git bisect — when the bug appeared
```
git bisect start <bad> <good>
git bisect run <test-command>     # e.g. make test, pytest -x tests/test_bug.py
```
~10 iterations covers ~1000 commits. End with `git bisect reset`; the final
report names the first bad commit — read its diff before theorizing.

## Log-point bisection — where in the pipeline
Place probes at the *midpoint* of the suspected path, not at the ends.
Each probe answers a yes/no: "did execution reach here with sane state?"
Halve the remaining segment per probe. Three probes cover eight segments.

## Feature-flag bisection — which subsystem
When flags can disable suspected subsystems independently, bisect over flag
combinations: disable half, repro, narrow. Track which combination is the
minimal failing set — that combination is the interaction bug.

## Data bisection — which input
Sort the failing input set, test the midpoint, narrow like git bisect. The
minimal failing input is usually 1–3 lines after reduction; shrink it
manually once localized (also: `delta-debugging` if your tooling supports
it).

## Flake bisection — which timing
For intermittent failures, run the repro in a loop `while :; do test ||
break; done` and bisect over *frequency* rather than presence: a change
that drops flake rate 90% is localized evidence even without a deterministic
repro.
