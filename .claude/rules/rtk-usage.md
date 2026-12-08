---
always: true
---

# RTK Usage

rtk (Rust Token Killer) is a token-optimizing CLI proxy: it rewrites heavy dev
commands into distilled output (60-90% savings on dev operations). This
steering makes routing through rtk a discipline, not a suggestion.

## Rules

1. **Dev commands go through rtk.** Version control, builds, tests, file
   inspection — route them via rtk (`rtk git status`, not `git status`). Where
   the environment wires a rewrite hook, it rewrites commands automatically and
   transparently; where it does not, route manually. Do not bypass the hook for
   commands it covers.
2. **Meta commands run directly, never wrapped.** `rtk gain` (savings
   analytics), `rtk discover` (missed opportunities in session history), and
   `rtk proxy <cmd>` (raw, unfiltered execution for debugging) are invoked as
   themselves — rtk is the one command not proxied through rtk.
3. **Verify the binary.** If `rtk gain` fails or behaves unexpectedly, check
   `which rtk` and run `rtk gain` again after resolving: a name collision with
   an unrelated `rtk` package (e.g. Rust Type Kit) is known, and different
   projects may carry different rtk builds — do not assume a version. `rtk gain`
   responding with the savings analytics header is the functional proof that the
   right binary is on PATH.
4. **Truth-critical status reads go raw.** Before any destructive operation
   (checkout/restore/reset/clean) and after any fleet stop, read repository
   state unfiltered — `rtk proxy git status --porcelain` — before acting on
   it. The rtk-filtered `git status` drops projection rows (`.acds/`,
   `.claude/`, `.kiro/`) and `D` rows; it has already reported a main
   checkout "clean" while 45 files were dirty (incident 2026-09-09).
   Filtered output is for economy; truth-critical reads pay the raw cost.
5. **Known rewrite gaps — prefer the direct form.** Two invocation shapes
   bypass the rewrite hook and run unproxied: venv-relative interpreters
   (`.venv/bin/python -m …`, 203 recorded misses) and heredoc-bodied
   `git commit` (741 recorded misses). Where a direct rtk form exists,
   invoke it instead (`rtk pytest`, `rtk ruff`) so the command stays
   governed and counted.

## Provenance

Derived from the owner's user-global RTK.md — owner-authored, so no
third-party license constraint; machine-specific references (personal
CLAUDE.md imports, session-history locations, hook wiring in personal
settings) generalized out: the steering governs *routing discipline*, not
environment plumbing. The canonical command reference is rtk's own
documentation, not this file.

`inclusion: always` is load mode within a resolved project (RFC-002 steering
`inclusion`, RFC-003 two-tier composition) — always-on for the adopting
project, correct for routing governance. Cross-project admission is the
Manifest gate (packet-scoped per decision
2026-09-12-packet-scoped-steering.md: inert at menu, binds on accept) and is
unchanged by the system tier. Cross-machine admission is the consented
system tier: `scope: global` with `system: {default: false}` (RFC-002
`system:` contract block, eligibility rules A1-A6) makes this steering
*offered but never pre-selected* by `acds install --global`, whose selection
step is the only user-level install path — consent recorded per item, and a
`scope: project` Artifact can never reach a user home whatever flags say
(RFC-014 §Workspace vs Consumer Commands, `acds install --global`, amended
2026-12-05). Supersedes the earlier "never widen `scope` to `global`" note:
owner decision OQ4, design
`docs/design/2026-12-05-system-tier-steering-install-selection.md` §16 —
the tier is the consented path, and project composition is unaffected.

Measurement condition: an `auditing-token-economy` baseline snapshot MUST be
recorded before this patch lands, so the A-B delta of rules 4-5 is measurable
against a recorded baseline rather than vibes (the skill's own baseline/A-B
workflow). Baseline at proposal time (rtk discover): 44.8% adoption,
~233K tokens recoverable.
