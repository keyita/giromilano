# Applying Design Patterns

Pick the pattern the problem demands — never a pattern for its own sake. The
decision checklist guards against over-engineering as much as the catalog helps.

## When to use this skill
- Architecting a component where construction, variation, or decoupling is hard.
- Refactoring rigid code (growing type-switches, complex construction, tangled
  notifications).
- NOT for general code quality (use `clean-code`) — only when a real structural
  problem points at a pattern.

## Selection guide (problem → pattern)
| Problem | Pattern | Key idea |
|---|---|---|
| Complex construction, many optional params | Builder | step-by-step, fluent |
| Create objects without naming the exact class | Factory | encapsulate instantiation |
| Multiple interchangeable algorithms | Strategy | interface + swap at runtime |
| Add behavior without touching the class | Decorator | wrap and extend |
| Notify many objects of a change | Observer | publish/subscribe |
| Make incompatible interfaces work together | Adapter | bridge old↔new |
| Same skeleton, varying steps | Template Method | hooks on a fixed outline |
| Exactly one instance | Singleton | use sparingly — prefer injection |

## When to reach (and when not to)
- **Builder** — more than ~3 constructor params, some optional.
- **Factory** — the concrete type is decided at runtime by input/config.
- **Strategy** — a type-switch that keeps growing → extract interface + impls
  (this is the OCP fix in `applying-solid-principles`).
- **Observer** — several parts react to one event; prefer a built-in event bus
  where the platform has one.
- **Decorator** — cross-cutting behavior (logging, caching, validation) without
  editing the core; keep chains shallow (2–3).
- **Adapter** — integrate legacy/third-party code with an incompatible interface.
- **Singleton** — avoid; prefer dependency injection. If unavoidable, make it
  immutable and explicit.

## Anti-patterns
- Singleton abuse → global state, untestable → inject instead.
- Factory everywhere → over-engineering → plain construction when the type is known.
- Deep decorator chains → undebuggable → cap at 2–3, consider composition.
- Observer sprawl → spaghetti notifications → a clear event hierarchy/bus.
- Pattern for pattern's sake → needless complexity → apply only on demand.

## Decision checklist (before applying any pattern)
- [ ] Is there a real problem this solves, or am I over-engineering?
- [ ] Does it simplify the code, or add abstraction nobody needs?
- [ ] Can I state in one sentence why this pattern fits here?
- [ ] Is this the simplest pattern that solves the problem?

Framework-specific realizations (DI scopes, builder annotations, reactive
messaging) belong in your framework's docs, not here.
