# Context7 Docs Lookup

Fetch current library/framework documentation through the Context7 MCP server
instead of trusting training data. Use whenever the question is about a
library, framework, SDK, API, CLI tool, or cloud service — including
well-known ones (React, Next.js, Prisma, Express, Tailwind, Django, Spring
Boot) — for API syntax, configuration, version migration, library-specific
debugging, setup, or CLI usage. Prefer this over web search for library docs.

Do not use for: refactoring, writing scripts from scratch, debugging business
logic, code review, or general programming concepts.

## The flow

1. **Resolve the library ID** — `resolve-library-id` with the library name and
   what to look up, unless the user gave an exact `/org/project` ID.
2. **Select the best match** — exact name match, description relevance, code
   snippet count, source reputation (official beats community forks), higher
   benchmark score. Rephrase on poor results ("next.js", not "nextjs").
   Version-specific IDs when the user mentions a version ("React 19").
3. **Query per concept** — `query-docs` with the selected library ID and a
   single concept. Multi-concept questions split into separate calls with the
   same library ID — unless the concepts genuinely interact, combined queries
   dilute ranking and return shallow results per topic.
4. **Answer from the fetched docs** — cite the library version when relevant.

## Guidelines

- **Be specific**: describe what to look up; keep each query to one concept.
- **One topic per query**: resolve once, query per concept.
- **Version awareness**: prefer version-specific library IDs when available.
- **Official sources first**: when multiple matches, prefer official/primary
  packages over community forks.

---

> Provenance: merged and adapted from the Upstash context7 installer's global
> rule (`~/.claude/rules/context7.md`) and global skill
> (`~/.claude/skills/context7-mcp/SKILL.md`), retrieved 2026-09-12. The rule
> carried the when/why (triggers, exclusions); the skill carried the how
> (activation detail and step flow) — heavily overlapping, merged here into a
> single artifact rather than ported as two. **License: MIT** — Derived from
> Upstash Context7 installer content — MIT, (c) 2021 Upstash, Inc. Do not
> treat the `sources:` entry as copying permission (researching-sources: never
> cite as permission).
