# Architecture Patterns

A reference pack: each pattern states what it is, when it wins, and what it
costs. Consulted by the Architect role when designing; not a decision in
itself — pair with `acds.behaviour.reasoning` and ADR recording.

## Monolith (modular)

**Is:** one deployable unit with enforced internal module boundaries.
**Wins:** simplest ops story; transactions and refactors stay in-process;
team can move fast at small-to-medium scale.
**Costs:** scaling is all-or-nothing; one module's failure can take the
whole unit; boundaries erode without discipline.
**Use when:** early stage, domain count low, ops capacity limited.

## Layered (n-tier)

**Is:** horizontal layers (presentation → application → domain → data) with
downward-only dependencies.
**Wins:** familiar; separable concerns; testable domain core.
**Costs:** anemic models and "pass-through" layers are common failure
modes; layer count is ceremony without a rule enforcing direction.
**Use when:** CRUD-shaped systems with modest domain logic.

## Microservices

**Is:** independently deployable services around business capabilities,
each owning its data.
**Wins:** independent scaling and deployment; failure isolation; clear
ownership.
**Costs:** distributed-systems tax (latency, consistency, observability,
versioning) paid forever; requires platform maturity.
**Use when:** org scale justifies it — not as a default.

## Event-driven

**Is:** components communicate via events over a broker; producers don't
know consumers.
**Wins:** temporal decoupling; easy fan-out; resilient to consumer downtime.
**Costs:** eventual consistency is hard to reason about; debugging crosses
process boundaries; schema evolution needs governance.
**Use when:** genuine asynchrony in the domain (notifications, telemetry,
pipelines) — not for request/response needs.

## Hexagonal (ports & adapters)

**Is:** domain logic at the center; outside world behind ports (interfaces)
with adapters (implementations).
**Wins:** domain is framework-free and testable; infrastructure swaps are
localized.
**Costs:** more interfaces than a simple system needs; mapping layers add
code.
**Use when:** domain logic is the asset (complex rules, long-lived core).

## CQRS

**Is:** separate read and write models.
**Wins:** each side optimized independently; read scaling; audit-friendly
event log (with event sourcing).
**Costs:** eventual consistency between models; two models to maintain;
operational complexity.
**Use when:** read/write shapes genuinely diverge (heavy query side,
audit trails) — rarely a starting architecture.
