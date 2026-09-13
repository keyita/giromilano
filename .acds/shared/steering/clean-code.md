---
id: acds.steering.clean-code
kind: steering
version: 1.0.1
owner: acds-core
title: Clean Code
description: "Always-on code quality governance; triggers on every code change; keywords: readability, naming, dead code, duplication."
license: Apache-2.0
lifecycle: stable
scope: project
inclusion: always
---

# Clean Code

Code is read far more often than it is written. Every change MUST keep the
codebase easier to read, not harder.

## Rules

1. **Names carry meaning.** A name states what the thing is or does
   (`retryingClient`, not `cli2`). No abbreviations that require tribal
   knowledge.
2. **No dead code.** Commented-out blocks, unreferenced helpers, and
   feature-flagged paths nobody can enable are deleted, not archived
   in-place.
3. **Duplication is a debt with interest.** The second occurrence is the
   cue to extract; the third is a violation.
4. **Functions do one thing.** If a function's behavior cannot be stated in
   a single sentence without "and", split it.
5. **Tests are code.** The same naming, dead-code, and single-purpose rules
   apply to tests.
6. **Match the surrounding style.** Local convention beats personal
   preference; consistency beats cleverness.
