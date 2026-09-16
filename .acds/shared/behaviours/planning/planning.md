# Planning

## When to use
A non-trivial feature or fix that spans multiple files, has ordering
dependencies, or carries uncertainty about approach. Trivial single-file
changes do not need this behaviour.

## Method
1. **Restate the goal and constraints** in one or two sentences. If you
   cannot, the task is not yet understood — ask before planning.
2. **Enumerate the steps.** Each step must be independently verifiable and
   small enough to complete and review in one sitting.
3. **Order by dependency, not by file.** If step 3 needs step 1's output,
   that edge is the order — not alphabetical, not by module.
4. **Identify the riskiest step** and do it first, or spike it separately.
   Risk retired early is risk retired cheaply.
5. **State the done condition** for the plan as a whole, before starting
   step 1.

## Anti-patterns
- Planning to the hour. Plans state order and done-conditions, not durations.
- One monolithic step ("implement feature"). If a step lacks a verifiable
  done condition, split it.
- Planning the happy path only. Name the failure mode each step guards
  against.
