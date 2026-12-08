# Verifying Components

Prove a Home Assistant custom component against the three surfaces that can
contradict you: **a local copy** you drive by its API and its real interface,
**the house installation** read read-only without a token, and **the
providers** read at the same moment as the component's own refresh. Every
technique here was born proving one integration and is stated so it works for
the next one; the scripts are parameterized, the credentials come from the
environment, and the safety rules below are part of the skill, not advice.

## When to use

- A change to a component must be proven beyond unit tests: the config flow,
  the translated strings, the entities and devices, a Lovelace card, a dialog.
- A claim about the interface is about to be made or was just made («it's
  fixed», «the card is in the list») — the real interface is the only judge.
- The installed version of a component must be shown to be exactly what was
  reviewed.
- The component's numbers must be checked against the provider's own answers.

## The techniques

| # | Technique | Answers | Script(s) |
|---|-----------|---------|-----------|
| T1 | Read a provider through a key that lives in a container: the probe goes by stdin into the container that holds the key, prints shapes and counts, never values | «what does the provider actually answer?» | recipe only — `references/recipes.md` |
| T2 | Drive a local copy through its API: onboard a fresh copy over REST, sign in the way the page does (`login_flow` + token exchange), then REST and WebSocket for everything else | «set up and read a copy with nobody at the browser» | `scripts/ha_local_api.py`, `scripts/ha_local_ws.py` |
| T3 | Read the house recorder inside its container, read-only (`mode=ro`): latest row per entity, attributes by name, never the config entries | «what does production actually show?» | `scripts/ha_recorder_read.py` |
| T4 | Same-moment comparison: wait until the account's refresh marker entity is seconds old, read the provider immediately, compare by the integration's own rules, print **verdicts only** | «do the numbers match right now?» | `scripts/ha_same_moment_compare.py` |
| T5 | Card outside a browser: download the served module, feed the registries and states as a made-up `hass` object, headless Chromium takes the picture — light and dark | «what does the card look like with real data?» | `scripts/ha_card_offline_shot.sh` |
| T6 | Drive the real interface: full Chromium over the DevTools protocol, the session written into the page's storage, then walk the shadow roots, press real buttons, measure, screenshot | «what does a person actually see?» | `scripts/ha_ui_session.py` + `ha_ui_walk_dialog.py`, `ha_ui_walk_save.py`, `ha_ui_inspect.py` |
| T7 | Installation proof: compare installed files with the checkout one by one (`LC_ALL=C`, same sort order), check the index names the module, count the component's log lines, see the accounts re-read after restart | «does the house run what was reviewed?» | `scripts/ha_install_proof.py` |
| T8 | Design previews: a small builder renders two proposals, light and dark, with invented data; headless Chromium turns them into pictures the owner chooses between | «which look, before building?» | `scripts/ha_card_mockups.py` |

T6 is the heart: it found the truth three times when server-side evidence
said everything was fine. Go to `references/techniques.md` for each
technique's method, limits, and pitfalls; `references/mistakes.md` holds the
ten lessons this skill was distilled from.

## The rules

1. **Provider keys never enter a skill and are never printed.** A probe runs
   inside the container that already holds the key and prints shapes, counts,
   and verdicts — described by type and format, never by value.
2. **The login of a test copy comes from the environment** (`HL_USER`,
   `HL_PASS`) **or from a file outside every repository** — never written in
   a script, a catalog, or a chat.
3. **The Home Assistant of the house is read only.** A restart or an
   installation there happens only with the owner's explicit go. The scripts
   that can act on it refuse to run without one.
4. **A copy that belongs to someone else is never stopped, restarted,
   purged, or changed.** Make your own copy under another name (with
   `ha-local --name <yours>`), and take it down when you are done.
5. **Config entries are never read** — they hold the keys in clear text, on
   the house as in any copy.
6. **Comparisons print verdicts, not amounts.** Files with real numbers and
   browser profiles are deleted after use.
7. **The routers are reached only through `rtk proxy ssh`, and only by the
   one who keeps them.** Everyone else routes their questions through that
   person.

## Who may run what

A **worker** proves on a copy of its own with invented accounts: T2, T5 with
invented data, T6 on its own copy, T8, and the project's own no-session
proofs (the project skill, e.g. `ha-local-test`). The techniques that touch
real keys (T1), the house (T3, T4, T7), or a signed-in session with real
data (T6 on the owner's copy) belong to the **coordinator**. The split is a
safety rule, not a rank.

## References and scripts

- `references/techniques.md` — each technique in detail: method, limits,
  pitfalls, which script realizes it and what to parameterize.
- `references/mistakes.md` — the ten mistakes this skill was distilled from
  and the lesson each one teaches.
- `references/recipes.md` — the recipes that replaced the dropped scripts:
  the in-container provider probe (T1), writing an integration's comparison
  rules for the same-moment skeleton (T4), and preparing a fresh copy by
  onboarding over REST (T2).
- `scripts/` — the eleven cleaned scripts. Every one runs `--help`;
  credentials only from the environment; no machine-specific paths.
