---
name: plan-then-execute
description: 'Full planning pipeline before implementation: grill requirements → establish
  context → research repository → specify requirements → design architecture → plan
  implementation → plan review → APPROVED → implement → verify; triggers on Medium+
  tasks where rework risk outweighs planning cost; keywords: planning pipeline, grill,
  requirements, research, spec, architecture, plan, approval.'
---

# Plan Then Execute

Declarative workflow (RFC-003); execution is Control Plane scope (RFC-012).

| Agent | Produces | Consumes | Effort |
|-------|----------|----------|--------|
| acds.agent.architect | clarified-requirements | task-request | heavy |
| acds.agent.architect | shared-context | clarified-requirements | heavy |
| acds.agent.architect | research-digest | clarified-requirements, shared-context | heavy |
| acds.agent.architect | requirements-spec | clarified-requirements, research-digest | heavy |
| acds.agent.architect | architecture-decisions | requirements-spec, research-digest | heavy |
| acds.agent.architect | implementation-plan | requirements-spec, architecture-decisions | heavy |
| acds.agent.tester | plan-review | requirements-spec, implementation-plan | heavy |
| acds.agent.backend | implementation | implementation-plan | standard |
| acds.agent.tester | verification | implementation | standard |
