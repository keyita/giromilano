# Context Budget

## When to use
Whenever material is about to enter your context: file reads, search
results, logs, test output, documentation, transcripts. If a fetch
would add raw bulk, this behaviour applies before it runs.

## Method
1. **Server-side first.** Prefer a capability that consumes the tokens
   server-side so you don't: distilled summaries, structured extracts,
   matched excerpts, symbol tables — over any tool that returns raw
   text for you to filter in-context.
2. **Narrow before you fetch.** Query with precise targets — paths,
   symbols, patterns, line ranges — so filtering happens at the source,
   not in your context window.
3. **Compression is a layer, not a memory.** A compression or
   distillation layer (compression provider class, e.g. Caveman-style
   tools) belongs between the capability servers and context assembly,
   transparent to tool calls. Route bulk material through it; never
   manually re-summarize in-context what a tool can distill
   server-side, and never bake the summaries into the content that
   requests the material.
4. **Sample, then widen.** No distilling capability available → fetch
   the smallest slice that answers (head, structure, one range), widen
   only if it proves insufficient.
5. **Suggest, never install.** If a recurring bulk-read pattern would
   be cheaper with a distilling or compression capability, suggest the
   install to the human with the `mcp-registry.yaml` entry that would
   resolve it.

## Failure modes
Dumping whole logs, corpora, or transcripts into context; reading raw
output in order to summarize it yourself — paying twice, once to read
and once to hold; applying compression inside content instead of
beneath context assembly; treating a cached distillation as current
when freshness matters; re-suggesting the same install every session
instead of once, with the registry mapping.
