# Practicing TDD

Follow RED-GREEN-REFACTOR for every unit of behavior. Never write implementation
code before a failing test proves it is needed.

## When to use this skill
- Implementing any new feature, bugfix, or behavior change.
- Any time you are about to write implementation code — stop and write the test
  first.
- NOT for exploratory spikes or throwaway prototypes explicitly marked as such.

## The cycle

| Step | Action | Rule |
|---|---|---|
| RED | Write one failing test for the next smallest piece of behavior | Run it; confirm it fails for the expected reason, not a typo or setup error. |
| GREEN | Write the minimal code to make the test pass | No extra behavior, no speculative branches beyond what the test requires. |
| REFACTOR | Clean up implementation and test code | Run the full suite after every change; commit only when green. |

One behavior increment per cycle — do not batch multiple behaviors into one RED.

## Non-negotiable rules
- NEVER write implementation code before a failing test exists for it.
- If implementation was written without a preceding failing test, DELETE it and
  restart from RED — do not retrofit a test around existing code.
- A test that never failed proves nothing — always watch it fail before making
  it pass.
- Do not skip REFACTOR when code or test is unclean; never refactor while red.
- Commit at GREEN or after REFACTOR, never mid-cycle.

## When the next behavior is ambiguous
If the expected behavior for the next test is not clear from the task, ask —
do not guess and test the wrong behavior.

## Review checklist
- [ ] Does every implementation line trace to a test that failed before it existed?
- [ ] Was each new test observed failing before its implementation was written?
- [ ] Is the suite green before the change is considered done?
- [ ] Were refactor steps done only while green?

TDD governs the writing *order*; what to cover (test pyramid, test-double
choice) is a test-architecture concern — see `designing-test-strategy`.
