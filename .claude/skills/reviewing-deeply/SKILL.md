# Reviewing Deeply

Multi-perspective code review with consequence-based severity classification and
cross-checking between perspectives.

## When to use
Changes touch multiple subsystems, large diffs need cross-checking, or
security/database/concurrency concerns require multiple review lenses. Not for
docs-only updates or small single-file edits where a lightweight review suffices.

## Workflow

### 1. Understand the Change

- Read the full diff before forming opinions.
- Check surrounding context for conventions.
- Review with the same rigor regardless of author.

### 2. Review Perspectives

Apply these lenses to the change:

| Perspective | Focus | When |
|---|---|---|
| Test Auditor | Test authenticity, missing cases | Always |
| Edge Case Analyst | Boundaries, error paths, hidden connections | Always |
| Contract Auditor | API contracts, lifecycle completeness | Always |
| Security Reviewer | Auth, attack surfaces, input handling | Auth, endpoints, tokens |
| Performance Analyst | Hot paths, resource exhaustion | Loops, caches, allocations |
| Database Reviewer | Queries, migrations, data modeling | Schema, queries, indexes |

### 3. Classify Findings

**Severity scale (consequence-based):**
- **P0**: Blocks merge — data loss, security breach, broken build.
- **P1**: Should fix before merge — incorrect behavior, contract violation.
- **P2**: Consider fixing — fragile pattern, missing edge case.
- **P3**: Minor — naming, clarity, minor improvement.
- **P4**: Out of scope — cosmetic, pre-existing.
- **Obs**: Not a bug — fragile, works by coincidence, worth knowing.
- **Nit**: Style, naming, comments — no functional impact.

Severity comes from **consequences**, not mechanism. "Unused parameter" is a
mechanism. "Removing this check has no test to catch it" is a consequence.

### 4. Cross-Check

Before finalizing:

- **Contradictions**: two perspectives recommending opposite approaches? Flag both.
- **Convergence**: multiple perspectives flagging the same area? Trace the
  combined consequence — it may be worse than any individual finding.
- **Weak evidence**: assertions without demonstration? Downgrade or drop.
- **Scope creep**: suggestions to redesign what exists? Downgrade to P4.

### 5. Format Output

For each finding:

```
**P{n}** `file:line` — One-sentence finding.

Evidence: what you see in the code, and what goes wrong.
Practical judgment: worth fixing now, or acceptable tradeoff?
```

Observations: `**Obs** file:line — …`. Nits: `**Nit** file:line — …`.

### 6. Post the Review

Open with what the change does well. A review that only lists problems teaches
authors to dread reviews. Post findings per the project's platform convention
(inline PR comments / review file) — never REQUEST_CHANGES or APPROVE as a
reviewing agent; findings and verdicts go to the human acceptor (author ≠
acceptor).
