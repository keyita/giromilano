# Code Navigation

## When to use
Locating definitions, references, call paths, or impact across a
codebase — anything wider than one already-known file. Also before
reading any file wholesale: if you are opening a file to find one thing
in it, you are navigating, and this behaviour applies.

## Method
Probe first (acds.behaviour.capability-probing) and hold the result for
the session. Two layers, used top-down only when present:

- **Graph layer is available** if a graph/repo-map provider reports a
  built index for this repo. The **main** provider is **graphify**
  (`graphify-out/graph.json` present, built by `graphify .` / refreshed by
  `graphify update .`); **kirograph** is the registered fallback
  (`kirograph status` exits 0 with an index). When both indexes exist,
  graphify is the graph layer and kirograph is tried only when the graphify
  index is absent or stale. A provider reporting "not initialized" / no index
  means it is not ready — try the next provider, or fall through to the
  symbol layer.
- **Symbol layer is available** if your tool list contains a symbol-search
  tool. On Claude that is `mcp__serena__*` (the serena MCP server); on Kiro
  it is the native **`code`** tool (BuiltIn.Code) — always present in the
  runtime, no MCP install required — with `@serena`/`@kirograph` as an
  additional layer when the org installs them. If unsure on Claude, run
  `serena tools list`; on Kiro the `code` tool is always there.

1. **Graph layer first, when available — narrow the search space.** With
   the main provider graphify: `graphify query "<question>"` (BFS;
   `--dfs`, `--budget N`), `graphify explain "NODE"`, `graphify path "A" "B"`,
   or `graphify affected "X"` (reverse impact) to find where the thing lives.
   With kirograph (the fallback, used only when the graphify index is absent
   or stale): `kirograph context <task>` / `kirograph query <symbol>` /
   `kirograph architecture`. Do not start at grep while any graph index exists.
2. **Symbol layer second — work inside the narrowed set.** Use the symbol
   tool your runtime grants — `code` on Kiro (`operation: search_symbols /
   lookup_symbols / get_document_symbols`), `mcp__serena__*` on Claude — for
   definitions and file overviews against the candidates from layer 1, never
   against the whole repository. Kiro's `code` covers symbol *search and
   overview*; for cross-repo *find-usages/references* or symbol-level edits
   it has no native equivalent, so an installed `@serena` (references,
   `replace_symbol_body`) is the tool there, and a targeted grep is the
   honest fallback when neither is present — that is layer 4, not a defect.
3. **Ask for distilled results.** Definition bodies, reference lists,
   call paths — structured answers, not file dumps.
4. **Fallback: repository-native.** Only when neither a graph nor a symbol
   tool answers the query — no graph index, and the symbol layer either
   absent (Claude without serena) or unable (Kiro `code` for a references
   query) — grep or ripgrep for the identifier, then read targeted line
   ranges. Still layered: narrow by path first, then read ranges; never
   whole files. On Kiro a symbol *lookup* is never a legitimate grep — the
   native `code` tool is always present; grep is the fallback only for what
   `code` cannot do (references, cross-repo usages).
5. **Suggest, never install.** If graph or symbol tooling is absent and
   the repo is large enough that grep-only navigation is visibly costing
   tokens, suggest the install to the human. The graph/repo-map providers
   are adopted differently: **graphify** is CLI + hook only
   (`uv tool install graphifyy`, wired via `acds.hook.graphify-index` —
   it has **no** `mcp-registry.yaml` entry by design); **serena** and
   **kirograph** resolve through `mcp-registry.yaml` (serena = symbol-server,
   kirograph = graph/repo-map). Point at `recommendations.yaml` for the
   one-line accept.

Graphify (main), kirograph (fallback), and serena are this org's preferred
providers for the two classes — detected environment capabilities, never
required dependencies. graphify is adopted CLI/hook-only (no MCP); serena
and kirograph resolve per-org via `mcp-registry.yaml`. grep + git remain
the portability baseline when the probe comes back empty.

The task-workflow companion for the graph layer is
`acds.skill.navigating-with-graphify` (the how of graphify queries, building
and refreshing the graph); `acds.hook.graphify-search-gate` is its
enforcement surface — a preToolUse nudge toward `graphify query` before raw
search/read. This behaviour stays the when/why: ranking and semantics
unchanged.

## Failure modes
Reading whole files to answer a symbol query; grep-ing the entire
repository when a probed graph or symbol tool is available; running
symbol queries against the full repo instead of the narrowed set — the
layering inverted; treating a specific provider as a required dependency —
providers are resolved per-org via `mcp-registry.yaml`; trusting a stale
index without verifying against the working tree.
