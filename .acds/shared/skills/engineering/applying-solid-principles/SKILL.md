# Applying SOLID Principles

Detect SOLID violations by signal, fix them by a known refactoring, review by
checklist. SOLID serves readability and changeability — not a goal in itself.

## When to use this skill
- Designing class hierarchies, interfaces, or module boundaries.
- Reviewing code for responsibility, extensibility, or coupling problems.
- When a change forces edits across many classes, or a type-switch keeps growing.
- NOT for general code quality, naming, or formatting (use `clean-code`).

## The five, in one line each
- **S — Single Responsibility**: one unit, one reason to change.
- **O — Open/Closed**: open for extension, closed for modification.
- **L — Liskov Substitution**: a subtype must stand in for its base without surprises.
- **I — Interface Segregation**: many focused interfaces beat one broad one.
- **D — Dependency Inversion**: depend on abstractions, not concretions.

## Detect violations by signal
- **SRP** — name contains "And"/"Manager"/"Handler"; can't state the purpose
  without "and"; methods touch unrelated data or ignore most fields.
- **OCP** — an `if/else`/switch on type or status that keeps growing; adding a
  type means editing core code.
- **LSP** — a subtype throws where the base doesn't, returns null where the base
  returns a value, or needs a type-check before a call.
- **ISP** — empty or "not supported" method implementations; an interface with
  10+ methods; clients using disjoint subsets.
- **DIP** — concrete construction inside business logic; imports of specific
  implementation libraries; tests needing real infrastructure.

## Violation → refactoring
| Violation | Fix |
|---|---|
| SRP — god class | Extract class; move method |
| OCP — type switching | Strategy or Factory (see `applying-design-patterns`) |
| LSP — broken inheritance | Composition over inheritance; extract interface |
| ISP — fat interface | Split into role interfaces |
| DIP — hard dependency | Dependency injection (constructor) |

## LSP contract rules
Subtypes may not strengthen preconditions, weaken postconditions, break the
base's invariants, or mutate inherited state unexpectedly.

## Review checklist
- [ ] SRP: more than one reason to change?
- [ ] OCP: will a new type/feature force edits here?
- [ ] LSP: are subtypes usable wherever the base is?
- [ ] ISP: any empty/throwing method implementations?
- [ ] DIP: does high-level code depend on concretions?

SOLID is a means, not an end — apply it where it reduces the cost of change, not
reflexively. Language-specific examples (DI container syntax, builder helpers)
belong in your framework's docs, not here.
