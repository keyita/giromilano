# Researching Repository

Produce an **evidence digest** of how the codebase actually implements the
behavior a task touches, so the next planner designs against reality. The
digest is for the planner who follows — every claim carries `file:line`
evidence or it doesn't ship.

## When to use

Before designing a change to code the agent hasn't fully traced: new
features threading through existing subsystems, behavior that must match
precedent, or refactors whose blast radius is unknown.

Not for: greenfield projects with no code to research, or changes already
covered by a current, trusted digest.

## Workflow

1. **Frame from the requirements** — what questions must the code answer
   for a design to be safe? (Where does X enter? Who calls Y? What breaks
   if Z's shape changes?)
2. **Trace, don't browse.** Follow the actual paths: entry point → call
   chain → data flow → persistence. Reading adjacent-but-unconnected code
   is browsing; it produces trivia, not evidence.
3. **Find the extension points** — where does the codebase *expect* to be
   extended? (hooks, registries, interfaces, plugin seams). A design that
   uses an existing seam beats one that invents a parallel one.
4. **Map the test landscape** — what's covered, what's fragile, what
   patterns do existing tests follow.
5. **Write the digest** — findings with evidence, unknowns named as
   unknowns, and the 3–5 facts that most constrain the design.

## Digest shape

```markdown
# Research digest: <task area>

## How it works today
- <claim> — `path/file.py:42` (evidence, not recollection)

## Extension points
- <seam> — how the codebase expects change here

## Test landscape
- <what exists, what it proves>

## Unknowns (named, not guessed)
- <question — what it would take to answer>

## Design constraints (the facts that bind)
1. <constraint> — because <evidence>
```

## Principles

- **Evidence or it didn't happen.** Every claim cites file:line. Uncited
  claims are hypotheses — label them as such.
- **Written for the next agent.** The digest is a hand-off artifact: assume
  the reader hasn't done this trace.
- **Unknowns are findings.** "I couldn't determine X" with the reason is
  honest output; silence is a hole the design falls into later.
- **Bounded by the design questions.** Research serves the design, not
  curiosity. Stop when the framing questions are answered.

## Anti-patterns

- **The tour guide**: narrating directory structure nobody asked about.
- **Evidence-free confidence**: "the auth flow uses tokens" without a line
  number — the planner can't verify, so can't trust.
- **Research as delay**: digests that grow past what the design needs are
  avoidance with a scholarly veneer.
- **Stale digest reuse**: last month's trace cited as current. If the code
  moved, redo the trace.
