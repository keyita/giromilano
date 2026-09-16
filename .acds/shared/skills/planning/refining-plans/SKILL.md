# Refining Plans

Iteratively refine plans until they are clear, actionable, and testable.

## When to use
Unclear acceptance criteria or no definition of done; vague implementation
steps; tests mentioned only as afterthought; ambiguous requirements with
multiple interpretations. Not for emergency hotfixes or explicit
brainstorm-without-planning requests.

## Principles

1. **Plans must be actionable.** Every step concrete enough that another agent
   could execute it without guessing.
   - ✗ "Improve error handling"
   - ✓ "Add try-catch to API calls in user-service.ts, return 400 with error message"
2. **Push back on unclear requirements.** Ask questions before proceeding. If
   you can't write a test for it, the requirement is ambiguous.
3. **Tests define requirements.** Writing test cases forces disambiguation.
4. **TDD is non-negotiable.** All plans follow Red → Green → Refactor.

## TDD workflow

### Red phase — write failing tests first
Define success criteria through concrete test cases: happy path, edge cases
(boundaries, empty, null), error conditions, integration points.

**If you can't write the test, you don't understand the requirement. Stop and ask.**

### Green phase — make tests pass
- Correctness first; hardcode if needed; just enough logic.
- Resist the urge to improve code. Run tests frequently.

### Refactor phase — mandatory
Captures insights discovered during implementation: rename for clarity,
simplify complex conditionals, extract repeated code (rule of three: 10+
lines repeated 3+ times). All tests stay green; no new features (that's a new
Red phase).

## Plan checklist

- [ ] Clear context explaining why.
- [ ] Specific, unambiguous requirements.
- [ ] Test cases defined before implementation.
- [ ] Step-by-step implementation approach.
- [ ] Explicit refactor phase.
- [ ] Verification steps.

## Tips

- Start with tests.
- Be specific. "Update API" is not a step.
- Always refactor: even if code looks good, ask "how could this be clearer?"
- Keep plans manageable: >10 files or >5 phases → split.
