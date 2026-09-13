# Capability Probing

## When to use
At the start of a task, before choosing how to run a step that a
server-side capability could serve better than raw context tools:
code navigation, documentation lookup, compression, quality analysis.
Re-apply when the environment changes mid-task (a server appears or
disappears), not on every step.

## Method
1. **Enumerate what the runtime actually exposes.** List the tools and
   MCP servers present in this session. Probe by calling, not by name:
   a server named for a capability may not provide it; one with an
   unrelated name may.
2. **Classify by provider class, not vendor.** Symbol-server,
   graph/repo-map, docs lookup, compression, quality analysis. Classes
   are stable; vendors are per-org choices resolved via
   `mcp-registry.yaml`.
3. **Branch on the probe.** IF a capability class is available → prefer
   it, especially where it returns distilled or structured results
   instead of raw text. ELSE → repository-native fallback (grep,
   targeted file reads, the repo's own language tooling) — and state
   which branch you took.
4. **Suggest, never install.** If a missing capability would materially
   cut token cost or raise quality, suggest the install to the human:
   name the provider class, the expected benefit, and the
   `mcp-registry.yaml` entry that would resolve it. Never run a package
   manager or edit the registry yourself.
5. **Cache the probe result for the session.** A probe is knowledge
   about the environment; re-probing every step spends the tokens the
   probe was meant to save.

## Failure modes
Assuming a capability from a server's name; hard-depending on one
vendor where a class-level fallback exists; silently degrading to raw
context reads without noting the fallback; installing or configuring
tooling without the human's act; re-probing so often that probing costs
more than it saves.
