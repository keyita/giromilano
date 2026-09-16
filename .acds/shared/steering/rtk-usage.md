---
id: acds.steering.rtk-usage
kind: steering
version: 1.0.0
owner: acds-core
title: RTK Usage
description: "Always-on command-routing governance for the rtk CLI proxy; triggers on every dev CLI invocation; keywords: rtk, token savings, compression, CLI proxy, command routing, meta commands, name collision, rtk gain verification."
license: Apache-2.0
lifecycle: draft
scope: project
inclusion: always
sources:
  - ref: ~/.claude/RTK.md
    retrievedAt: 2026-09-13
    took: the governance discipline in full (dev commands through rtk, meta commands direct, hook-based rewriting, name-collision check); usage examples compressed to rules; machine-specific references generalized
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

## Provenance

Derived from the owner's user-global RTK.md — owner-authored, so no
third-party license constraint; machine-specific references (personal
CLAUDE.md imports, session-history locations, hook wiring in personal
settings) generalized out: the steering governs *routing discipline*, not
environment plumbing. The canonical command reference is rtk's own
documentation, not this file.

`inclusion: always` is load mode within a resolved project (RFC-002:318,
RFC-003 two-tier composition) — always-on for the adopting project, correct
for routing governance. Cross-project admission is the Manifest gate
(packet-scoped per decision 2026-09-12-packet-scoped-steering.md: inert at
menu, binds on accept); `scope: project` keeps this artifact out of
`acds install --global` (RFC-014:191-192). Never widen `scope` to `global`:
this steering is for adopters only by design.
