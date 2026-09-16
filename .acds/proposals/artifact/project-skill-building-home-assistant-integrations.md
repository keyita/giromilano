---
artifact: project.skill.building-home-assistant-integrations
kind: artifact
diff: "id: project.skill.building-home-assistant-integrations\nkind: skill\nversion:\
  \ 0.1.0\nowner: project\ntitle: Building Home Assistant Integrations\ndescription:\
  \ \"Home Assistant custom-integration build and debug discipline: config and options\
  \ flows, DataUpdateCoordinator vs push, entity and registry conventions, async-only\
  \ event-loop rules, config-entry lifecycle, unique-id stability, manifest and requirements\
  \ hygiene, translations, quality scale; triggers when writing or changing code under\
  \ custom_components/; keywords: home assistant, hass, custom component, config flow,\
  \ coordinator, entity, unique id, integration, quality scale, hacs, hassfest.\"\n\
  license: Apache-2.0\nlifecycle: experimental\nscope: project\ncontentFile: SKILL.md\n\
  agents:\n  - acds.agent.backend\n  - acds.agent.architect\n  - acds.agent.tester\n\
  sources:\n  - ref: \"https://github.com/home-assistant/developers.home-assistant\
  \ — docs/core/integration/config_flow.md, options_flow.md, integration_fetching_data.md,\
  \ creating_integration_manifest.md, core/integration-quality-scale/rules/* (config-flow,\
  \ config-entry-unloading, appropriate-polling, devices) — read via Context7 (/home-assistant/developers.home-assistant)\"\
  \n    retrievedAt: 2026-09-13\n    took: \"verified stances only: ConfigFlow subclass\
  \ with domain=DOMAIN and manifest config_flow:true; async_setup_entry / async_unload_entry\
  \ with entry.runtime_data cleanup; ConfigEntryAuthFailed -> SOURCE_REAUTH via async_step_reauth;\
  \ DataUpdateCoordinator subclass + _async_update_data + async_config_entry_first_refresh\
  \ (ConfigEntryNotReady -> retry) and UpdateFailed(retry_after=...) for rate limits;\
  \ CoordinatorEntity with _handle_coordinator_update; manifest requires pinned requirements\
  \ + quality_scale (required for new integrations) + codeowners/documentation/iot_class;\
  \ DeviceInfo(connections=(CONNECTION_NETWORK_MAC,...), hw_version, sw_version, model,\
  \ via_device) with _attr_has_entity_name\"\n"
rationale: 'Project-local skill for HA custom-integration build/debug discipline (config/options/reauth
  flows, coordinator, entity+registry conventions, async hygiene, manifest/quality-scale).
  Not covered by the community catalog, which has no HA content. Kind by capability:
  procedure -> skill.'
confidence: 0.72
---

## What it is

A project-local skill (`project.skill.building-home-assistant-integrations`) capturing the
build/debug discipline for a Home Assistant custom integration. Kind chosen by capability,
not taste: it is a *procedure* (capability) → **skill**; the always-on hard rules go to the
steering proposal, the API reference to the knowledge proposal.

## Content outline (SKILL.md)

1. **Project shape** — `custom_components/<domain>/{__init__,config_flow,const,coordinator,
   <platform>}.py`, `manifest.json`, `translations/` + `strings.json`, `quality_scale`.
2. **Config-entry lifecycle** — `async_setup_entry` / `async_unload_entry`, store the client
   on `entry.runtime_data`, unload platforms first, remove listeners/subscriptions in the
   unload path (quality-scale rule `config-entry-unloading`).
3. **Config vs options vs reauth** — `ConfigFlow(domain=DOMAIN)` + `async_step_user`;
   `async_get_options_flow`; `ConfigEntryAuthFailed` → `SOURCE_REAUTH` / `async_step_reauth`.
4. **Data fetching** — `DataUpdateCoordinator` with `_async_update_data`,
   `async_config_entry_first_refresh` (raises `ConfigEntryNotReady` to retry setup),
   `UpdateFailed(retry_after=…)` for rate limits, `always_update` when data is `__eq__`-able;
   polling interval justified per the `appropriate-polling` rule; push/webhook or SSE as the
   alternative when the source supports it.
5. **Entities and registries** — `CoordinatorEntity`, `_attr_has_entity_name`, stable
   `unique_id` derived from immutable identifiers (never a mutable name), `DeviceInfo`
   connections/serial + `hw_version`/`sw_version`, `via_device` for hub topologies.
6. **Async hygiene** — never block the event loop (`hass.async_add_executor_job` for sync
   libraries), no `time.sleep`/blocking `requests`, `asyncio.timeout` around I/O.
7. **manifest.json / requirements** — pinned requirement versions, `codeowners`,
   `documentation`, `issue_tracker`, `integration_type`, `iot_class`, `loggers`; version bump
   rule for user-visible/entity changes.
8. **Quality scale + CI** — the repo's hassfest + HACS gates are the floor; treat the quality
   scale rules as the checklist, not an aspiration.
9. **Testing** — `pytest-homeassistant-custom-component` `hass` fixture, config-entry setup
   fixtures, entity state assertions; the repo's `requirements.test.txt` gate.

## Why not already covered

The community catalog has a generic `acds.agent.backend` + `acds.skill.debugging-systematically`
— nothing about HA. HA is a large, opinionated, fast-moving framework with its own review
process (hassfest/HACS) and its own failure modes (blocking the loop, unstable `unique_id`,
missing unload cleanup, unpinned requirements). A generic backend agent reasons about HA from
training data; this skill encodes the current documented stances with provenance.

## Wiring (follow-up, not in this proposal)

Project-local skills reach `.claude/skills/` only by being **composed** by a declared agent
(same mechanism as the catalog-skill gap in the manifest proposal). After this artifact is
authored, add to `acds.yaml`:

- `agents.backend.overrides.composes.skills.N: {op: add, value: project.skill.building-home-assistant-integrations}`
- (and on `architect`/`tester` if their lanes should carry it)

## Confidence

0.72 — the HA docs stances are verified; the *shape* (skill vs behaviour) and the exact
section set are the unverified parts. Below the 70%-caveat line is close: **verify
assumptions** — in particular whether this should be one skill or split (e.g. a separate
`debugging-home-assistant`), and whether the community catalog would rather host it
(second-consumer trigger) once a second HA project exists.
