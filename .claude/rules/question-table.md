---
always: true
---

# Question Table

**When:** whenever a response asks the user one or more questions or requests
decisions — clarifications, confirmations, open decisions, review items.

**Rule:** present them as a single markdown table with exactly these columns,
so the user can answer by number and always sees a recommended default.

| # | Question | Recommended choice / action |
|---|---|---|
| 1 | What must be decided, stated so it can be answered in a few words | The option you recommend + a brief reason (one clause) |

## Rules

- Number questions sequentially (`1`, `2`, …) so the user can answer by number
  (e.g. "1 yes, 2 keep").
- One decision per row; split compound questions.
- Always fill the recommendation. If you genuinely have no preference, say so
  and state what information would decide it.
- Put any needed context before the table, short; the table itself stays
  scannable (no multi-paragraph cells).
- A single yes/no confirmation (e.g. "push now?") still uses a one-row table.

## Failure modes

Questions buried in prose; several questions in one bullet list instead of a
table; a row that bundles two decisions; an empty or missing recommendation;
multi-paragraph table cells.
