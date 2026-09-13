# Code Navigation

## When to use
Locating definitions, references, call paths, or impact across a
codebase — anything wider than one already-known file. Also before
reading any file wholesale: if you are opening a file to find one thing
in it, you are navigating, and this behaviour applies.

## Method
Probe first (acds.behaviour.capability-probing) and hold the result for
the session. Two layers, used top-down only when present:

- **Graph layer is available** if `kirograph status` exits 0 and reports
  an index for this repo. "Not initialized" (or no index) means the graph
  layer is not ready.
- **Symbol layer is available** if your tool list contains `mcp__serena__*`
  (Claude) / `@serena` (kiro); if unsure, run `serena tools list`.

1. **Graph layer first, when available — narrow the search space.** Use
   `kirograph context <task>` (distilled candidate set), or
   `kirograph query <symbol>` / `kirograph architecture` to find where the
   thing lives. Do not start at grep while a graph index exists.
2. **Symbol layer second — work inside the narrowed set.** Use the
   `mcp__serena__*` tools (definition, references, call paths) against the
   candidates from layer 1, never against the whole repository.
3. **Ask for distilled results.** Definition bodies, reference lists,
   call paths — structured answers, not file dumps.
4. **Fallback: repository-native.** Only when the probe found neither a
   graph nor a symbol tool, grep or ripgrep for the identifier, then read
   targeted line ranges. Still layered: narrow by path first, then read
   ranges; never whole files.
5. **Suggest, never install.** If graph or symbol tooling is absent and
   the repo is large enough that grep-only navigation is visibly costing
   tokens, suggest the install to the human with the `mcp-registry.yaml`
   entry that would resolve it (serena = symbol-server, kirograph =
   graph/repo-map).

Kirograph and serena are this org's preferred providers for the two
classes, resolved per-org via `mcp-registry.yaml` — detected environment
capabilities, never required dependencies. grep + git remain the
portability baseline when the probe comes back empty.

## Failure modes
Reading whole files to answer a symbol query; grep-ing the entire
repository when a probed graph or symbol tool is available; running
symbol queries against the full repo instead of the narrowed set — the
layering inverted; treating a specific provider as a required dependency —
providers are resolved per-org via `mcp-registry.yaml`; trusting a stale
index without verifying against the working tree.
