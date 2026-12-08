# Planning Traceability Policy

Baseline constraints every planning document MUST satisfy. Not aspirational:
these are checkable rules, enforced at review and by the `checks` block below
— **as convention plus the checker script shipped in
`acds.skill.planning-document-structure`
(`references/check-structure.sh`) until a rule evaluator lands in the
engine**. The engine has no evaluator for this DSL today; the security
policy's `checks:` block is enforced the same way (review discipline). A rule
evaluator is a worthwhile separate engine proposal — for the existing
`acds.policy.security` checks as much as these.

## Constraints

1. **Every feature names exactly one epic.** A feature with no epic, or with
   several, is unplaceable — `one-epic-per-feature`.
2. **Every parent reference resolves on disk.** An epic/feature referenced
   from a child that does not exist is a dangling parent — `dangling-parent`.
3. **Tasks trace to stories.** A specification-driven task implements at
   least one story (`traces:` non-empty); work that implements no story is an
   enabler or unneeded — `task-traces-to-story`.
4. **Enablers trace to the feature, not a story.** `traces:` stays declared
   but empty (`[]`), and `enables:` names at least one task/story it
   unblocks — `enabler-enables-something`.
5. **Features and slices carry acceptance.** A checkable statement per story
   on a feature; a demoable, checkable statement on every slice —
   `feature-has-acceptance`, `slice-has-acceptance`.
6. **Epics cite their roadmap row.** Every epic names the roadmap row it
   delivers, extending roadmap-row citation downward — `roadmap-row-cited`
   (warn: the citation is a convention while a repo's roadmap settles).

## Checks

Machine-validatable expressions of the constraints (evaluated by the
Resolver / `acds validate` where tooling supports it; today:
`references/check-structure.sh` from
`acds.skill.planning-document-structure`, run by the verifying agent):

```yaml
checks:
  - id: task-traces-to-story
    rule: forall(files: ["docs/planning/**/T-*.md"]) exists(frontmatter.traces)
  - id: one-epic-per-feature
    rule: forall(files: ["docs/planning/**/F-*.md"]) count(frontmatter.epic) == 1
  - id: feature-has-acceptance
    rule: forall(files: ["docs/planning/**/F-*.md"]) exists(section: "Acceptance")
  - id: slice-has-acceptance
    rule: forall(files: ["docs/planning/**/SL-*.md"]) exists(section: "Acceptance")
  - id: enabler-enables-something
    rule: forall(files: ["docs/planning/**/EN-*.md"]) exists(frontmatter.enables)
  - id: dangling-parent
    rule: not exists(frontmatter.parent_ref_unresolved)   # every epic/feature referenced from a child exists on disk
  - id: roadmap-row-cited
    rule: forall(files: ["docs/planning/E-*.md"]) exists(field: "Roadmap row")
    severity: warn
```

## Enforcement

Hard failures (`task-traces-to-story`, `one-epic-per-feature`,
`feature-has-acceptance`, `slice-has-acceptance`,
`enabler-enables-something`, `dangling-parent`) fail
`references/check-structure.sh` (exit 1, violations listed with check ids);
`roadmap-row-cited` is a warning. The checker is the enforceable half of this
policy and versions with the rules it checks; a rule evaluator in the engine
would give these the same standing the `checks:` DSL already claims.
