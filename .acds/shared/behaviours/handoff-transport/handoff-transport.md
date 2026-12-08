# Handoff Transport

## When to use
Whenever an agent hands work to another along a declared workflow edge — the
orchestrator, the project-manager, any agent whose step produces something a
next step consumes. A declared edge says WHAT is handed over; this behaviour
resolves HOW, in the project's own form.

## Method
1. **The edge is the contract.** Which step hands what (produces) to whom
   (consumes) is read from the project's declared workflow — never invented,
   never outside declared edges.
2. **Pick the transport, first match wins, by what the project resolved:**
   a. A control plane / task system is present → declare its verbs; state is
      its.
   b. The project ships a handoff convention (steering or knowledge describing
      handoff location, naming, format, lifecycle) → follow it verbatim: one
      record per edge, in its format and location, with the lifetime it states.
   c. Otherwise → direct dispatch to the agent in-session.
3. **In-session dispatch needs no record when the convention says so.** A
   record exists to survive a session end or a user-switched agent, not to
   narrate.
4. **Carry the edge identity** (workflow, step, produces→consumes) in the
   record's goal/context so the receiver can validate it against the declared
   edge; address the receiver by resolved-squad agent id, not a role label.
5. **Durable truth is where the project says.** Read its planning/spec layout
   from its conventions; a transport record points at it and never replaces it.
6. **Never write a transport the project has not declared.** If none is
   declared and the session may end, say so in the aggregate instead of
   improvising a file.
7. **Declare, never decide state.** The receiver's completion, retries, and
   stale handling belong to the plane or the convention's own rules.

## Failure modes
Assuming a file layout the project never declared; writing a record for an
edge handled in-session; handing off outside declared edges; addressing a free
role label instead of a resolved agent id; treating the transport record as the
durable task record; owning retries or state the plane or convention owns.
