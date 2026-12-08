---
name: navigating-with-graphify
description: "Use graphify's knowledge graph to answer codebase/architecture/dependency questions before grep or wholesale file reads, and to build graphs from code or other media; triggers when graphify-out/ exists or when a repo-map would cut search cost; keywords: graphify, graph query, path, explain, affected, repo-map, knowledge graph, code navigation."
---

# Navigating with graphify

> Adapted from the graphify skill (`graphifyy`, MIT OR Apache-2.0,
> © 2026 Safi Shamsi). Re-shaped to ACDS size gates: thin core here, heavy
> and optional material in `references/`. The installed `graphify install`
> skill is the version-matched authority for deep mechanics; this canonical
> port exists to compose onto agents and project to any runtime.

## When to use

- A codebase/architecture/dependency question wider than one known file —
  query the graph **before** grep or reading files wholesale.
- Impact analysis ("what breaks if I change X") → `graphify affected`.
- Building/refreshing the graph after code or document changes.

Pairs with `acds.behaviour.code-navigation` (the *when/why* layering:
graph → symbol → grep). This skill is the *how* of the graph layer.

## Precondition

The graph layer is ready only when `graphify-out/graph.json` exists. If it is
absent, the graph is not built — fall through to the symbol/grep layer
(code-navigation) and surface that a one-time `graphify .` build is the
adoption step (it may need a backend/API key; the LLM-free `--code-only`
builds from AST without one).

## Navigate (the core — load `references/query.md` for the full flow)

```bash
graphify query "<question>"            # BFS: what is X connected to?
graphify query "<question>" --dfs      # DFS: how does X reach Y?  (--budget N)
graphify path "<A>" "<B>"              # shortest relationship path
graphify explain "<concept>"           # one node + everything it connects to
graphify affected "<X>"                # reverse impact: what depends on X
```

Answer using **only** what the subgraph contains; cite `source_location`; never
invent edges. If the graph lacks the information, say so and widen or fall back.
`references/query.md` carries the query-expansion step (match the graph's own
vocabulary, never invent tokens) and the work-memory loop (`save-result`,
`reflect`) — load it when running real queries.

## Keep fresh (load `references/update.md`)

```bash
graphify update .        # LLM-free incremental re-extract of changed files
```

Run after modifying code. A committed `graph.json` is rewritten whole on each
build — a large diff is expected, not churn.

## Reference index (load on demand, by axis)

### Navigate
- `references/query.md` — query/path/explain full flow, vocab expansion, work-memory.
- `references/update.md` — incremental `update`, `--cluster-only`, manifest.
- `references/hooks.md` — git post-commit hook + native session integration.

### Ingest (build graph nodes from non-code media — each optional)
- `references/ingesting.md` — `graphify add <url>` + `--watch`: URL/PDF/image/
  video auto-detection and folder watching.
- `references/ingesting-audio-video.md` — audio/video via Whisper transcription.
- `references/extraction-spec.md` — advanced: the semantic extraction schema
  (node IDs, edge confidence, hyperedges). Load only when debugging extraction.

### Export & interop
- `references/exporting.md` — Neo4j / FalkorDB / GraphML / SVG / Obsidian.
- `references/multi-repo-merge.md` — clone + merge multiple repos into one graph.

## Failure modes

Grep-ing before querying an existing graph; trusting a stale index without
`update`; inventing query tokens absent from the graph vocabulary; treating the
graph layer as ready when `graph.json` is absent; hallucinating edges the
subgraph does not contain.
