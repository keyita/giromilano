# Source Library

Vetted upstream material for agent/definition authoring. This is the
"where to look first" map: before authoring or revising any agent,
skill, or governance content, consult the relevant section here, then
the upstream itself. Entries record what each source is good for and
its **staleness character** — how often it moves and therefore how much
an update-review should trust its retrieval date.

When content is derived from any of these, record it in the artifact's
provenance (`sources:`) — never present recalled material as original.

## Official — runtime vendors

| Source | Good for | Staleness |
|---|---|---|
| Claude Code docs (docs.anthropic.com / claude-code) | hooks semantics, settings shape, skills/agents layout, permission model | moves with CLI releases; check per minor |
| Anthropic engineering blog + cookbook | agent-design guidance, tool-use patterns, context engineering | occasional essays; slow |
| Kiro docs (kiro.dev) | steering/`, agent spec shape, agentSpawn hooks | evolving product; medium |
| agents.md | the cross-tool AGENTS.md convention | frozen-ish spec; rare |

## The project's own canon

| Source | Good for | Staleness |
|---|---|---|
| The project's design docs / specs | normative authority content must not contradict | per the project's process |
| The project's decision record (ADRs) | settled trade-offs; reopening needs new evidence | per the project's process |
| The project's review notes | accepted distillations — the path external content enters the project | per note |

## Ecosystem best practice

| Source | Good for | Staleness |
|---|---|---|
| skills.sh | community skill registry — prior art for skill shape, checklists, reviewable evidence | community; check before authoring any skill |
| awesome-* lists (agents, mcp) | breadth scan of ecosystem practice | community; slow churn |
| Model Context Protocol docs (modelcontextprotocol.io) | MCP server shapes for `mcp-registry.yaml` entries | spec-paced; slow |
| OpenAI / Google agent guidance | cross-vendor practice triangulation — never single-source a stance | occasional |

## Authoring rules of thumb

1. **Official beats community beats blog.** A stance contradicted by official
   docs is a bug in the stance; record which layer you took it from.
2. **Prefer stable URLs** (docs sections, repo files) over landing pages that
   move; a dead `ref` is a provenance failure.
3. **Every external stance gets `took:`** — one line on what was actually
   absorbed. If you can't say what you took, you didn't take anything; cite
   nothing.
4. **License check before close paraphrase.** `sources:` records provenance,
   never permission — check the upstream's license first.
