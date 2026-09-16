# Researching Before Changes

## When to use
Before proposing a change to a catalog Artifact, a Definition, a skill, or
anything that asserts "best practice" — new versions, new patterns, new tool
configurations. Not for mechanical edits (typos, rewording) that change no
claim.

## Method
1. **Current documentation first.** Check the current docs for the tool or
   library in question (`@context7`). A pattern remembered from training data
   may be versions stale; verify it is still the recommended shape.
2. **Community practice second.** Search for how others solve the same problem
   now (native web search/fetch where the runtime provides them). Look for
   convergence, not a single blog post.
3. **Prior decisions third.** Review the repo's ADRs/RFCs and rejected
   alternatives (the project's decision record) — a proposal that
   re-litigates a recorded rejection is malformed.
4. **Cite what you found** in the proposal: which doc, which version, which
   decision. Proposals grounded in stale or unverified patterns are the
   failure mode this behaviour exists to prevent.

## Failure modes
Proposing a deprecated API shape; citing a doc page that no longer exists;
contradicting a frozen RFC without acknowledging and arguing the change;
"best practice" claims with no source.
