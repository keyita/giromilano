# Designing Test Strategy

Tests are architecture. Design the test strategy before writing tests.

## When to use this skill
- Setting up testing for a new project, service, or module.
- Choosing test types, test doubles, or a contract-testing approach.
- Reviewing test coverage and quality, or a design doc's test-strategy section.
- Deciding mocks vs stubs vs fakes, or where the test pyramid should sit.

## Test pyramid
Many fast **unit** tests (one component isolated, dependencies doubled); some
**integration** tests (real components wired, boundaries: API↔DB, service↔queue);
few **E2E** tests (full system, critical journeys only). A common distribution
is roughly 80% unit / 15% integration / 5% E2E (a guideline, not a law — the
shape matters more than the exact split). Inverting the pyramid yields a slow,
brittle, expensive suite.

## Which level? (the quick decision)
- **Pure logic, no I/O** → unit test.
- **Crosses a boundary** (DB, network, filesystem, queue) → integration test.
- **Critical user flow** → E2E test.

Reach for the lowest level that actually exercises the behavior — the pyramid is
the consequence of this rule, not a quota to hit.

## Test doubles
- **Dummy** — parameter filler, never used.
- **Stub** — returns fixed values; control indirect inputs.
- **Fake** — working but simplified (in-memory DB, fake bus).
- **Spy** — records calls, delegates to the real thing.
- **Mock** — pre-programmed expectations; verify exact interactions.

Rules: prefer **fakes** over mocks for infrastructure; mock only at
architectural boundaries (external APIs, brokers); never mock the system under
test; one mock per test — needing many means the component does too much.

## Contract testing
For two services over an API or queue: consumer-driven contracts (the consumer
defines what it needs, the provider verifies). Run in CI before integration
tests; they replace most inter-service integration tests. Use for
independently-deployed services, event-driven systems with multiple consumers,
or when E2E is too slow/flaky.

## What to test per layer
| Layer | Test type | Focus |
|---|---|---|
| Domain (entities, value objects, aggregates) | Unit | Business rules, invariants, domain events |
| Use cases / application services | Unit | Orchestration, correct delegation |
| API / controllers | Integration | Request mapping, response/error codes |
| Repositories / persistence | Integration | Queries, transactions, data integrity |
| External integrations | Contract | Schema + protocol correctness |
| Critical user journeys | E2E | Happy path only |

## Test naming and structure
Name tests `[Subject] - [Scenario] - [Expected result]` — not `testPlaceOrder`
or `shouldWork`. Structure every test Given / When / Then, the three sections
explicitly separated.

## Coverage strategy
Line coverage is a vanity metric — aim for BEHAVIOR coverage: all business rules
and invariants (unit), all error paths (not just happy), boundary conditions
(empty/null/max/min/duplicates). Mutation testing reveals untested logic — use
it on the domain layer.

## Anti-patterns
- Testing implementation details → brittle; test behavior and outcomes.
- Shared mutable state between tests → flaky/order-dependent; isolate each.
- Over-mocking → tests pass, system broken; use fakes, test real behavior.
- Testing framework code → waste; test your logic.
- One giant integration test → slow, hard to diagnose; decompose.
- No error-path tests → false confidence; cover failures explicitly.

## Review checklist
- [ ] Pyramid respected (more unit than integration than E2E)?
- [ ] Doubles chosen right (fake > mock for infrastructure)?
- [ ] Contract tests for inter-service communication?
- [ ] Names follow `[Subject] - [Scenario] - [Expected result]`?
- [ ] Given/When/Then structure?
- [ ] All business rules + invariants covered by unit tests?
- [ ] Error paths explicitly tested? No shared mutable state? No testing of
      implementation details?

Pairs with `practicing-tdd` (TDD governs the writing *order*; this governs the
test *architecture*). Language-specific mocking syntax belongs in your test
framework's docs, not here.
