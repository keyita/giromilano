---
name: feature-development
description: 'Declarative feature flow architect → backend → tester with produces/consumes
  edges; triggers when a feature needs the full design→implement→verify cycle; keywords:
  feature, workflow, flow, plan, implement, verify.'
---

# Feature Development

Declarative workflow (RFC-003); execution is Control Plane scope (RFC-012).

| Agent | Produces | Consumes | Effort |
|-------|----------|----------|--------|
| acds.agent.architect | design | requirements | heavy |
| acds.agent.backend | implementation | design | standard |
| acds.agent.tester | verification | implementation | standard |
