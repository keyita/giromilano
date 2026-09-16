---
artifact: project.steering.home-assistant-conventions
kind: artifact
diff: "---\nid: project.steering.home-assistant-conventions\nkind: steering\nversion:\
  \ 0.1.0\nowner: project\ntitle: Home Assistant Integration Conventions\ndescription:\
  \ \"Always-on governance for this repo's integration code: async-only event-loop\
  \ discipline, config-entry lifecycle and unload cleanup, stable unique_id, translated\
  \ user-facing strings, pinned manifest requirements, quality-scale compliance, conventional\
  \ commits; keywords: home assistant, async, event loop, unique id, translations,\
  \ manifest, quality scale, conventional commits.\"\nlicense: Apache-2.0\nlifecycle:\
  \ experimental\nscope: project\ninclusion: always\n---\n# Home Assistant Integration\
  \ Conventions\n\nAlways-on constraints for code in `custom_components/giromilano/`.\
  \ These are the repo's hard\nrules; the generic `acds.steering.clean-code` still\
  \ applies on top.\n\n1. **Never block the event loop.** No `time.sleep`, no blocking\
  \ `requests`, no synchronous\n   file/network I/O in a coroutine path. Move sync\
  \ work to `hass.async_add_executor_job`;\n   wrap I/O in `asyncio.timeout`.\n2.\
  \ **Every config entry must unload.** If `async_setup_entry` registers a listener,\
  \ timer or\n   task, `async_unload_entry` removes it; unload platforms through\n\
  \   `async_unload_platforms(entry, PLATFORMS)` and only report success if it succeeded.\n\
  3. **`unique_id` is derived from an immutable identifier**, never from a mutable\
  \ name or an\n   index. Changing a `unique_id` orphans entities for every user —\
  \ treat it as a breaking\n   change.\n4. **User-facing strings are translated.**\
  \ New user-visible text goes through\n   `translations/` + `strings.json`, not string\
  \ literals in code (hassfest enforces part of\n   this).\n5. **`manifest.json` requirements\
  \ are pinned** (exact versions), and the manifest version is\n   bumped when user-visible\
  \ behaviour or entities change.\n6. **Do not poll what can be pushed** — and justify\
  \ every polling interval against the\n   quality-scale `appropriate-polling` rule.\n\
  7. **Quality scale is the checklist**, not an aspiration: a change must not regress\
  \ the\n   declared `quality_scale`. The repo's hassfest/HACS CI is the floor.\n\
  8. **Conventional commits** for every commit; the CI and release flow assume the\
  \ discipline.\n9. **Tests accompany behaviour changes** (`requirements.test.txt`\
  \ + pytest); a behaviour\n   without a failing-if-regressed test is not done.\n"
rationale: Always-on steering for this repo's HA hard rules (async-only, unload cleanup,
  stable unique_id, translated strings, pinned requirements, quality scale). Governance
  -> steering (AE5); not covered by clean-code/security.
confidence: 0.72
---

## What it is

An always-on **steering** artifact (`inclusion: always`) for this repo's HA conventions —
capability → behaviour, governance → steering (AE5). It is projected to
`.claude/rules/home-assistant-conventions.md`.

## Why not already covered

`acds.steering.clean-code` governs readability/duplication; `acds.policy.security` governs
secrets/dependencies/input handling. Neither knows HA: nothing in the resolved catalog stops
an agent from blocking the loop, omitting unload cleanup, destabilising a `unique_id`, or
adding untranslated strings. These are the failure modes that actually get HA integrations
rejected (hassfest / HACS / core review) and that break existing users on upgrade.

## Why steering, not a skill

These are constraints that must hold on *every* code change, not a procedure invoked for a
task — the AE5 boundary. `inclusion: always` puts them in `.claude/rules/` where they cannot
be skipped. A skill would only fire when the agent remembers to invoke it.

## Placement

Project-local `project.steering.home-assistant-conventions` under
`.acds/artifacts/steering/`. It is repo-specific (`custom_components/giromilano`, this repo's
CI), so project scope — not the shared catalog. If a second HA integration appears, this is a
promotion candidate (RFC, AE4).

## Wiring

Reaches `.claude/rules/` via either `steering.required: [project.steering.home-assistant-conventions]`
in `acds.yaml`, or by being composed by a declared agent. `steering.required` is the direct
route (the correct list form; the mapping shorthand some manifests use is silently ignored by
`parse_manifest`).

## Confidence

0.72 — the conventions follow directly from the verified HA docs and the repo's own CI, but
the exact rule set is an editorial choice. **verify assumptions**: rules 1–7 are documented
stances; rule 9 depends on a test harness that does not exist yet.
