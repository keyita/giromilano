# Acquiring Missing Competence

## When to use
You are about to do **competence-demanding, non-exploratory** work — designing
a UI, authoring an API/data contract, writing a parser, a security-sensitive
change, any task where *doing it well* needs craft a generalist does not
reliably have — and no skill in the session covers it. The move is to **acquire
the competence before producing**, not to improvise one-off.

Not for: exploration, spikes, throwaway prototypes, or trivial/reversible work
where improvising is cheaper than the competence would cost. Exploration is how
you find out *whether* the work is competence-demanding; this behaviour fires
once you know it is.

## The axis this covers (and the one it does not)
This is the **skill/competence** axis — missing *know-how* (how to design a UI
that is accessible, how to handle an office document correctly). The adjacent
**tooling** axis — missing *server-side capability* (symbol-server, docs lookup,
compression) — is `acds.behaviour.capability-probing`, whose disposition is
"suggest the install to the human via `mcp-registry.yaml`". Probe for tooling
there; acquire competence here. Run the tooling probe first — a missing skill
and a missing tool are different gaps with different owners.

## Method
1. **Name the competence, concretely.** "Design a settings UI that is keyboard-
   navigable and WCAG-AA" — not "do some UI". If you cannot name it sharply, the
   task is still exploration; stay there until you can.
2. **Check what is already composed.** The agent running this task composes some
   skills; the registered catalogs hold more. A competence you already have is
   not a gap — load the skill and proceed. Local absence is not ecosystem
   absence (`acds.behaviour.researching-before-changes`).
3. **If no suitable skill is available, ask AIEngineer** — the ecosystem
   maintainer owns the search-or-build lane. Hand off a request naming: the
   competence, the task that needs it, and whether you expect it exists upstream
   (search) or is genuinely new (build). AIEngineer surveys the ecosystem,
   proposes a skill (reuse-first, per `composing-definitions`), and the human
   accepts it through the catalog pipeline. You do not author the skill yourself
   mid-task, and you do not improvise the competence to avoid the ask.
4. **While the skill does not exist, say so and degrade honestly.** If the work
   cannot wait, produce the best effort you can AND flag it explicitly as
   done-without-the-competence (a known-gap note), so the result is not mistaken
   for expert work. A silent improvisation presented as competent is the failure
   this behaviour prevents.

## Failure modes
- **Improvising competence-demanding work** and presenting it as expert —
  shipping an inaccessible UI or a malformed contract because asking felt
  slower than guessing.
- **Firing on exploration** — demanding a skill for a spike or a throwaway,
  where the acquisition costs more than the work.
- **Confusing the two axes** — asking AIEngineer to build a skill when the gap
  was a missing MCP tool (`capability-probing`'s lane), or vice versa.
- **Authoring the skill yourself mid-task** instead of routing to AIEngineer —
  an unreviewed one-off skill is drift, not acquisition.
- **Asking for a skill that already exists** — skipping step 2's check of what
  is already composed and registered.
