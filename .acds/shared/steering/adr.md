---
id: acds.steering.adr
kind: steering
version: 1.0.1
owner: acds-core
title: Architecture Decision Records
description: "Invoke when a decision is architectural (irreversible or cross-cutting) and needs recording; keywords: ADR, decision, trade-off, why, alternatives."
license: Apache-2.0
lifecycle: stable
scope: project
inclusion: manual
---

# Architecture Decision Records

Decisions that shape the system beyond a single change — technology choices,
structural patterns, anything expensive to reverse — MUST be recorded as an
ADR before implementation proceeds.

## When this applies
- Choosing a library, framework, database, or external service.
- Establishing or breaking a structural pattern (layering, packaging).
- Any decision whose reversal cost is measured in days or more.

## When it does not
- Routine implementation choices inside an established pattern.
- Decisions already recorded — extend or supersede the existing ADR instead.

## Record shape
Each ADR states: **Context** (the forces at play), **Decision** (the choice,
active voice), **Status** (proposed/accepted/superseded), **Consequences**
(what becomes easier and harder), and **Alternatives considered** (with the
reason each was rejected).

## Rules
1. One decision per ADR; number ADRs sequentially; never edit an accepted
   ADR — supersede it.
2. The rejected alternatives are part of the record; a decision without
   them is unauditable.
3. An ADR is written *before* the implementation, not reconstructed after.
