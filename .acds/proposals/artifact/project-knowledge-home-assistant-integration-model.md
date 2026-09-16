---
artifact: project.knowledge.home-assistant-integration-model
kind: artifact
diff: "id: project.knowledge.home-assistant-integration-model\nkind: knowledge\nversion:\
  \ 0.1.0\nowner: project\ntitle: Home Assistant Integration Model\ndescription: \"\
  Reference pack for the Home Assistant runtime an integration plugs into: the hass\
  \ object, ConfigEntry lifecycle and runtime_data, entity/device/area registries,\
  \ the coordinator and listener model, the homeassistant.helpers surface, and the\
  \ pytest-homeassistant-custom-component test harness; keywords: home assistant,\
  \ hass, config entry, data update coordinator, entity registry, device registry,\
  \ helpers, test harness.\"\nlicense: Apache-2.0\nlifecycle: experimental\nscope:\
  \ project\ncontentFile: MODEL.md\nagents:\n  - acds.agent.architect\n  - acds.agent.backend\n\
  \  - acds.agent.tester\nsources:\n  - ref: \"https://github.com/home-assistant/developers.home-assistant\
  \ — docs/creating_integration_manifest.md, docs/core/integration/* , docs/integration_fetching_data.md\
  \ — read via Context7 (/home-assistant/developers.home-assistant)\"\n    retrievedAt:\
  \ 2026-09-13\n    took: \"the runtime object model: ConfigEntry + entry.runtime_data\
  \ as the per-entry store; PLATFORMS + async_unload_platforms unload path; DataUpdateCoordinator\
  \ as the shared-poll-state primitive with CoordinatorEntity consumers; DeviceInfo/registry\
  \ relationships (via_device, CONNECTION_NETWORK_MAC); pytest-homeassistant-custom-component's\
  \ hass fixture is the documented test harness (to be confirmed against the repo's\
  \ requirements.test.txt at authoring time)\"\n"
rationale: 'Project-local knowledge pack for HA''s runtime object model (hass, ConfigEntry/runtime_data,
  registries, coordinator, helpers, test harness) so agents stop reasoning about HA
  from stale training data. Caveat: knowledge is inlined into composing agents on
  claude-cli, so it costs standing context.'
confidence: 0.62
---

## What it is

A project-local **knowledge** pack (`acds.knowledge`-equivalent, id namespace `project`) so
agents reason about HA's runtime object model from an in-repo reference instead of stale
training data.

## Content outline (MODEL.md)

- The `hass` object and what lives on it; `HomeAssistant` vs `ConfigEntry`.
- Config-entry lifecycle and state machine: setup → loaded → reload → unload; `runtime_data`;
  `async_setup_entry`/`async_unload_entry`; `ConfigEntryNotReady` vs `ConfigEntryAuthFailed`.
- Data flow: `DataUpdateCoordinator` (poll, `_async_update_data`, listeners, `async_contexts`),
  push/webhook/SSE alternatives, `CoordinatorEntity` consumption.
- Registries: entity registry, device registry, area registry; `unique_id` rules;
  `DeviceInfo` fields and `via_device` topology.
- The `homeassistant.helpers` map (the parts an integration actually uses) and the
  `homeassistant.components.<platform>` entity base classes.
- Test harness: `pytest-homeassistant-custom-component`, `hass` fixture, config-entry
  fixtures, event-loop test discipline.
- Version/staleness note: HA core moves fast; this pack must be refresh-reviewed
  (`acds source-review` / the `researching-sources` procedure) at least per HA release.

## Why not already covered

The community catalog's `acds.knowledge.architecture-patterns` is framework-agnostic
(layering, monolith/microservices) and says nothing about HA. `source-library` is about
*where* to research, not the HA model. There is no HA knowledge anywhere in the resolved
catalogs.

## Cost caveat

Knowledge packs have **no native primitive on claude-cli** — the Harness Builder inlines the
whole pack into every composing agent's `.md` (recorded as a divergence). Every agent that
composes this pays its bytes on spawn. Keep it a tight reference (target < 4 KB), or host the
content in a skill instead (skills are loaded on demand) if the "always in context" cost is
unwanted. This is the main reason for the lower confidence.

## Wiring (follow-up)

Compose on `architect` + `backend` (+ `tester`) via `agents.<name>.overrides.composes.knowledge.N`
once authored; a knowledge pack cannot be declared directly in `acds.yaml`.

## Confidence

0.62 — **verify assumptions**: (a) whether knowledge-inlining cost is worth it vs folding the
model into the skill; (b) whether the test-harness claim matches this repo's actual
`requirements.test.txt` (currently absent — CI skips pytest without it).
