---
artifact: acds.manifest
kind: manifest
diff: "spec_version: \">=0.1\"\nproject:\n  name: giromilano\ncatalogs:\n  - id: acds-core\n\
  \    source: path:///home/key/.local/share/uv/tools/acds-engine/lib/python3.13/site-packages/acds_catalog\n\
  \  - id: acds\n    source: https://git.olivotto.net/ai-engineering/acds-catalogs/acds-catalog-community\n\
  entry_agent: orchestrator\ndefaults:\n  entryAgentSession: true\nagents:\n  orchestrator:\n\
  \    source: acds.agent.orchestrator\n    version: \"^1.2\"\n  architect:\n    source:\
  \ acds.agent.architect\n    version: \"^1.4\"\n    overrides:\n      reason: \"\
  plan-then-execute's planning skills are registry-bound only (skill.agents) and never\
  \ composed by the catalog architect, so they never project into .claude/skills/;\
  \ compose them explicitly\"\n      composes.skills.0:\n        op: add\n       \
  \ value: acds.skill.grilling-requirements\n      composes.skills.1:\n        op:\
  \ add\n        value: acds.skill.establishing-context\n      composes.skills.2:\n\
  \        op: add\n        value: acds.skill.researching-repository\n      composes.skills.3:\n\
  \        op: add\n        value: acds.skill.specifying-requirements\n      composes.skills.4:\n\
  \        op: add\n        value: acds.skill.designing-architecture\n      composes.skills.5:\n\
  \        op: add\n        value: acds.skill.planning-implementation\n      composes.skills.6:\n\
  \        op: add\n        value: acds.skill.triaging-task-size\n      composes.skills.7:\n\
  \        op: add\n        value: acds.skill.querying-context7-docs\n  backend:\n\
  \    source: acds.agent.backend\n    version: \"^1.3\"\n    overrides:\n      reason:\
  \ \"docs-lookup discipline for an API that moves fast (HA core); registry-bound\
  \ only in the catalog, compose explicitly so it projects\"\n      composes.skills.0:\n\
  \        op: add\n        value: acds.skill.querying-context7-docs\n  tester:\n\
  \    source: acds.agent.tester\n    version: \"^1.3\"\n    overrides:\n      reason:\
  \ \"plan-then-execute's plan-review step names reviewing-deeply + refining-plans,\
  \ and verification is two-stage; registry-bound only in the catalog, compose explicitly\"\
  \n      composes.skills.0:\n        op: add\n        value: acds.skill.reviewing-deeply\n\
  \      composes.skills.1:\n        op: add\n        value: acds.skill.refining-plans\n\
  \      composes.skills.2:\n        op: add\n        value: acds.skill.reviewing-two-stage\n\
  workflows:\n  feature-development:\n    source: acds.workflow.feature-development\n\
  \    version: \"^1.1\"\n  plan-then-execute:\n    source: acds.workflow.plan-then-execute\n\
  \    version: \"^1.1\"\nsteering:\n  required:\n    - acds.steering.rtk-usage\n\
  runtimes:\n  - claude-cli\nrecommendations:\n  mode: listed\n  accept:\n    - serena\n\
  \    - kirograph\n    - context7\n    - rtk\n"
rationale: 'Adoption completion for giromilano: declare the community catalog, entry
  agent, the four load-bearing squad agents (orchestrator/architect/backend/tester),
  both workflows, rtk-usage steering, and the composes.skills overlays without which
  plan-then-execute''s cited skills never project. Squad sized to the declared workflow
  edges; 8 of 12 agents excluded as dead weight. acds-core keeps the engine path://
  (bootstrap convention); acds named by portable Git URL.'
confidence: 0.82
baseSha256: c1049fee6d695d3ac51e9ef6c60830786fa09aa4873b7fb407e433532a237947
---

## Adoption completion for giromilano (RFC-011 OI4/OI2)

> **APPLIED 2026-09-13, with one amendment — left pending deliberately.** The engine has
> no honest terminal state for a proposal the human applied by hand:
> `acds proposals accept manifest/acds-manifest` refuses (`refusing to materialize:
> acds.yaml already exists … edit it, or reject the proposal`), and `reject` would
> falsify the record. Amendment: `architect` uses `composes.skills: {op: replace, value:
> [8 ids]}` instead of this proposal's `composes.skills.0..7: {op: add}` — the catalog
> architect's `composes.skills:` is an empty YAML key (`null`) and resolve rejects
> add-on-scalar (`overlay path 'composes.skills.0': cannot add to scalar [RFC-003/overlays]`).
> This proposal parsed cleanly; it died only at *application* — the reason manifest-kind
> proposals now need a resolve dry-run. Post-application verification: 33 artifacts
> resolved, 24 projected into 45 files, `acds doctor` healthy, `acds drift` clean,
> `.claude/agents/orchestrator.md` present with the entry-agent alias.


The prior run left the engine bootstrap output in place (`catalogs: [acds-core]`,
`agents: {}`, `workflows: {}`) while the projected `CLAUDE.md` already advertises
`.claude/agents/`, `.claude/skills/` and `.claude/rules/` — none of which exists, because
nothing is declared. This diff finishes the adoption.

### What this project is (classification)

- **Domain / runtime**: a Home Assistant custom integration (`custom_components/giromilano/`),
  Python, hosted by HA's async event loop; distributed via HACS / `custom_components`, so the
  runtime is the end user's HA instance, not this repo.
- **Maturity**: greenfield scaffold. `custom_components/giromilano/` holds only a
  `.gitignore`; `README.md` is 13 bytes; no `manifest.json`, no code, no tests. The CI is
  defensively written (hassfest/pytest skip when no component is present). Shaping stage.
- **Audience / governance**: private GitLab origin + public GitHub mirror
  (`keyita/giromilano`), full CI on both sides (GitLab: hassfest, pytest, tag-driven
  release, issue sync; GitHub: validate, release, issue sync), conventional-commit
  discipline. Every committed byte is effectively public through the mirror.
- **Catalog fit, by ACDS criteria**:
  - The squad, workflows and generic steering are not project-specific → shared
    **community catalog `acds`**. Reuse-before-invention satisfied.
  - A project-scoped `olivotto-net` catalog is **not** warranted: a catalog carries a
    release-pipeline cost amortized by ≥2 consumers, and one consumer does not justify it
    (reuse must not justify itself twice). Revisit when a **second** HA-integration
    consumer exists; then the HA Definitions below promote from `project.*` to a shared
    catalog via RFC (AE4).
  - Truly project-specific material (HA integration discipline, private/public mirror
    governance) belongs in **project-local `project.*` Definitions** under `.acds/artifacts/`
    — proposed separately in this inbox.

### Catalog sources

- `acds-core` keeps the engine-bundled `path://` that `render_bootstrap_manifest` writes.
  It is machine-local by design; a contractor re-runs `acds init` / `acds catalog add
  acds-core path://…`. If you want a host-independent Manifest, register it in the
  Workspace (`acds catalog add acds-core path://<engine catalog>`) — the registration
  overrides the per-id source (RFC-006 §Catalog Source Registration).
- `acds` is named by its **portable Git URL**, not an author clone path. Your Workspace
  registration (`acds: path://…/acds-catalog-community`) overrides it locally in
  clone-mode; another machine clones from the URL. (3d's manifest names the local path
  here — exactly the non-portable shape this avoids.)

### Squad: load-bearing vs dead weight

Both declared workflows route only to architect → backend → tester (`feature-development`);
`plan-then-execute` adds nothing beyond those three (architect x6, tester x2, backend x1).
Workflow definitions are **declarative prompt content only** — scheduling and the human
APPROVED gate are Control Plane scope (RFC-012); nothing here automates anything.

- **Load-bearing**: `orchestrator` (entry/router, required by `entry_agent`), `architect`,
  `backend`, `tester`.
- **Dead weight** (no declared workflow routes to them; their `consumes` are artifacts this
  repo never produces): `frontend` (no client/card/panel — add when a Lovelace card lands);
  `specification-editor` (`accepted-concepts/rfcs/decisions-log`); `product-reviewer`,
  `architect-reviewer`, `bdd-reviewer`, `conformance-reviewer` (`rfcs/proposals/kit-scenarios/
  conformance-kit/decisions-log`); `release-manager` (spec releases, where this repo's
  releases are CI tag-driven). `project-manager` is the one borderline case — the repo does
  have issue templates and an issue-sync job, so it is a plausible later addition, but no
  workflow routes to it and it is dead weight today.

Not merely inert: each reviewer also inlines `reviewing-discipline` (1.9 KB) +
`source-library` (2.7 KB) into its agent file and projects `researching-sources` — standing
context for a workflow that never calls them.

### Coverage audit by kind

`behaviours`, `policies`, `hooks` and most `knowledge` are not directly declarable in
`acds.yaml`; they arrive through the agents that compose them. The audit is therefore
"which agents/steering/workflows are declared", then what that closure reaches.

| Kind | Reached by the 4 declared agents | Gap |
|---|---|---|
| agent | orchestrator, architect, backend, tester | dead weight above |
| behaviour | planning, reasoning, capability-probing, code-navigation, context-budget, implementation, researching-before-changes (7/8) | `reviewing-discipline` correctly absent (reviewers only) |
| policy | `security` (via architect/backend/tester) | none |
| hook | `pre-tool-use-gate` (preToolUse — honoured), `stop-cleanup` (stop — honoured) | session hooks deliberately NOT declared: sessionOpen is not honoured by this runtime build |
| knowledge | `architecture-patterns` (architect), `source-library` (orchestrator) | `kirograph-config` is **orphaned** — no artifact composes it, so it can never project; it exists only as a `recommendations.yaml` link |
| steering | `clean-code` (always → `.claude/rules/`), `adr` (manual → inlined into architect) | `rtk-usage` (always) is composed by no agent and undeclared → never projects. Fixed here via `steering.required`. Failure prevented: sessions silently stop routing dev commands through `rtk` and reintroduce the token cost the setup exists to remove |
| skill | **only `debugging-systematically`** | **headline gap** — see below |

### The skill gap (why the overrides exist)

In engine 0.1.0.post1.dev190, `resolver.resolve` builds the closure from
`artifact.hooks + composes.*` only. A skill's `agents:` field feeds
`union_bidirectional` → `detect_cycle` — a cycle/diagnostics graph, never a pull
(`resolver.py:310-333`, consumed only at `resolver.py:607-610`). Empirically confirmed
against sibling project `3d`, which declares `plan-then-execute`: its `.claude/skills/`
holds exactly the four skills reachable via `composes` (`building-web-clients`,
`building-mobile-pwas`, `building-threejs-scenes`, `debugging-systematically`) and **not**
the eight skills `plan-then-execute` cites by comment.

So a declared `plan-then-execute` alone would hand the orchestrator a workflow whose steps
name skills absent from `.claude/skills/`. Failures the overrides prevent: no
grill/establish-context/research/specify/design/plan procedure for the architect; no
`reviewing-deeply`/`refining-plans` for the plan-review step or `reviewing-two-stage` for
verification; no `querying-context7-docs` discipline for an API surface (HA core) that
moves fast. Overlays are shallow additive deltas (RFC-003) and the sanctioned Manifest
idiom (the `acds` repo does the same for `composes.steering` / `hooks`).

Durable fix (not this project's call): the community catalog should compose these skills on
`architect`/`tester` (MINOR composes-growth), or the engine should treat `skill.agents` as a
resolution edge. Until then the overlays are the portable in-repo fix. **Verify against your
engine before treating them as permanent** — if a later engine makes `skill.agents` an edge,
these overlays double-add, and `add` on a list appends (harmless duplicates in `composes`,
but re-check after an engine bump).

### defaults.entryAgentSession: true

Decided. Sets `"agent": "orchestrator"` in `.claude/settings.json` (Claude's `agent`
settings key; `--agent` still overrides per run) and adds the
`Entry agent: orchestrator` line to the projected `CLAUDE.md`.

### Context cost (approx; measured from catalog content bytes)

- **Always-on at session start** (entry agent body + always-tier rules):
  `orchestrator.md` ≈ 6.6 KB (prompt 2.6 + inlined `researching-before-changes` 1.3 +
  inlined `source-library` 2.7) + `.claude/rules/clean-code.md` 1.2 + `security.md` 1.7 +
  `rtk-usage.md` 2.9 ≈ **12.4 KB**.
- **Per-agent, loaded on spawn**: `architect.md` 13.3 KB (5 behaviours + `adr` steering +
  `architecture-patterns` inlined), `backend.md` 8.3 KB, `tester.md` 8.2 KB
  (behaviours always inlined per RFC-002). Plus ~0.4 KB frontmatter each.
- **Skills, on demand (not inlined)**: `debugging-systematically` 3.3 KB; the 11 added
  skills 1.9–3.2 KB each (~29 KB total), loaded only when invoked.
- **Full 12-agent squad** would add ≈ 54 KB of agent bodies (88.6 KB vs 35.6 KB for the
  four) plus 8 more skills — all inert for these workflows. The minimal declaration is the
  token-economical choice (`context-budget` behaviour's own discipline).

### Apply

This proposal cannot be accepted in place: the engine's `accept` refuses to materialize a
`manifest` proposal when `acds.yaml` already exists (`materialize_manifest`: "refusing to
materialize: acds.yaml already exists"). By design — in a managed project the human edits
the contract. Apply by editing `acds.yaml` to match the diff, then
`acds resolve && acds project`, then commit `acds.yaml` + `.acds/` + projections
atomically (RFC-007 clone-and-work), then record the decision so `decisions.log` carries
the trail. The engine stays the writer for the `artifact` proposals in this inbox.

### Open questions

- **Engine**: is `skill.agents` intentionally not a resolution edge? If not, this is an
  engine defect rather than a catalog gap.
- **acds-core source**: keep the machine-local `path://` (bootstrap convention) or register
  it in the Workspace? Either way the Manifest is not portable for that entry.
- **project-manager**: declare it if the existing issue-sync job is part of the intended
  process.
- **@sonarqube**: declaring `tester` projects a `sonarqube` MCP server into `.mcp.json`
  with `${SONARQUBE_URL}`/`${SONARQUBE_TOKEN}` unset — a server that will fail to start.
  Set the env, or overlay `tester.tools` to drop `@sonarqube`.
