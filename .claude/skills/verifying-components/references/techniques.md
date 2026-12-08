# The techniques in detail

Each technique is stated apart from the integration it was born for. Read
the section for the question you have; the script column of SKILL.md's table
points at the tool. The safety rules of SKILL.md bind every technique.

## T1 — Read a provider through a key that lives in a container

- **Problem**: see what a provider answers, without a key passing through
  your hands.
- **Method**: the probe script goes by standard input into the container
  that already has the key (`ssh … 'docker exec -i <container> python3 -' <
  probe.py`). It takes the key from the container's own environment, and it
  prints variable names, counts, and shapes only: identifiers and amounts
  are described by type and format, never printed.
- **Gives**: the real shape of a provider's answers, so development can work
  against those shapes with no key anywhere nearby.
- **Limits**: it reads a real account with a real key, so it is the
  coordinator's technique, never a worker's. Each probe is written for one
  provider's endpoints; the reusable thing is the pattern, which is why only
  the recipe survives in `references/recipes.md`.
- **Guard in the text**: the probe never writes the key anywhere, never
  echoes it, and fails with a redacted error if a request is refused.

## T2 — Drive a local Home Assistant copy through its API

- **Problem**: prepare and read a local copy without a person at the browser.
- **Method**:
  1. Onboard a fresh copy over REST — `POST /api/onboarding/users` creates
     the first user, no browser needed (recipe in `references/recipes.md`).
  2. Sign in the way the page itself does: `POST /auth/login_flow` with a
     URL as `client_id`, `handler` `["homeassistant", null]` and a
     `redirect_uri`; send the credentials to `/auth/login_flow/<flow_id>`
     with the same `client_id`; exchange the resulting code at
     `/auth/token`.
  3. REST for what REST has; the WebSocket for what has no REST form —
     in current Home Assistant: the language, the translations, the
     dashboards (`lovelace/*`).
- **Gives**: a clean copy in the language you want; accounts, setup forms,
  and states read from outside; a dashboard written by API; the component's
  translated strings exactly as Home Assistant serves them.
- **Limits**: the sign-in token lasts about 30 minutes. The `language` of
  onboarding names only the areas: the copy's language is set with
  `config/core/update`, and entity names change only after a restart.
  `ha-local` gives the copy a sticky port per instance name — read it from
  `ha-local url`, pass it as `HL_BASE`.
- **Scripts**: `ha_local_api.py` (REST: language, states, setup form),
  `ha_local_ws.py` (WebSocket: language, translations, entity registry, a
  dashboard saved and read back).

## T3 — Read the house recorder without a token

- **Problem**: know what production shows, with no long-lived token and no
  login.
- **Method**: read the recorder database inside the container, read-only:
  `file:/config/home-assistant_v2.db?mode=ro`. The latest row of an entity
  is the one with the highest `state_id`; its attributes sit in
  `state_attributes`, joined through `attributes_id`. The reader prints
  entity ids, states as presence (or `unknown`/`unavailable` as-is), ages,
  and attribute **names** — never values.
- **Gives**: the states of production entities with no token and no key.
- **Limits**: the recorder writes a row only when a value changes, so the
  age of a steady sensor says nothing — see T4 for the cure. The reader may
  reach the house only over `rtk proxy ssh`, and only by the one who keeps
  the routers (rule 7); `ha_recorder_read.py` refuses any ssh command that
  is not `rtk proxy ssh` without an explicit `--keeper-go`.
- **Never**: the config entries. Not here, not anywhere (rule 5).

## T4 — Compare the integration with the provider at the same moment

- **Problem**: «the numbers match» means little when the account is in use —
  the two reads describe different instants.
- **Method**: wait until the account has just refreshed. The marker is the
  entity that changes at every poll (typically a `last update` sensor):
  when its latest recorder row is seconds old, every value of that account
  describes that instant. Then read the provider immediately, compare every
  value by the integration's own rules, and print verdicts only: `match`,
  `both empty`, or `DIFFERS` **described by type and format** — never an
  amount.
- **Gives**: a comparison that means something. In its proving run, every
  value of every account matched, read 4–39 seconds after each account's own
  refresh.
- **Limits**: the comparison rules belong to the integration, not the skill
  — you write them as a small rules module (recipe in
  `references/recipes.md`); the skeleton (the freshness loop, the verdict
  printer) is what the skill ships. Marker names and tolerances are part of
  the rules module.
- **Script**: `ha_same_moment_compare.py` — takes the recorder-read command,
  the provider-read command, and the rules module; nothing else.

## T5 — See a card outside a browser

- **Problem**: show a card with real data before there is a signed-in
  session (the card is a custom element; it only needs a `hass` object).
- **Method**: download the module the copy serves; read the registries and
  the states by API; a plain harness page loads the module, feeds it a
  made-up `hass` object built from the two JSON files; the headless Chromium
  screenshots the page, light and dark.
- **Gives**: the first honest pictures of a card, in both themes, before
  any interface work.
- **Limits**: it proves the card, not the interface — the card list and the
  editor are not there (that is T6). The registries/states files hold real
  values: the script deletes them, and the full screenshots, as soon as the
  trimmed pictures exist; the remaining pictures still hold real values, so
  delete them after use (rule 6).
- **Script**: `ha_card_offline_shot.sh` — generates the harness page from
  your card tag and entity list, fetches everything, shoots, cleans up.

## T6 — Drive the real interface

- **Problem**: see what a person sees and do what a person does, with no
  person — and prove claims about the interface instead of assuming them.
- **Method**: the full Chromium (not the screenshot-only headless shell —
  it cannot hold a session) with `--remote-debugging-port`, driven through
  its DevTools protocol over a WebSocket. The sign-in token from T2 is
  written into the page's storage (`localStorage.hassTokens`); the page
  wakes up signed in. Then walk the shadow roots (`element.shadowRoot ||
  element` — some elements keep their content in the light DOM), find real
  buttons by their labels, press them, wait, measure, take pictures; the
  page's own console errors are collected as you go.
- **Gives**: the truth about the interface. This technique found the empty
  dashboard, the missing picker tile, and the broken narrow head that other
  evidence had reported as fine.
- **Limits**: it walks by names and positions of one Home Assistant
  version's interface; a version change can move them — re-find them from
  the walk output, don't copy coordinates. It signs in as a user of the
  copy — never as the owner in the house (rules 3 and 4). Token lifetime
  is T2's (about 30 minutes).
- **Scripts**: `ha_ui_session.py` is the library (browser, session, deep
  shadow-root walk, screenshots, console problems). The examples show the
  three shapes of a walk: `ha_ui_walk_dialog.py` (open a dashboard, edit
  mode, the «Add card» dialog and its picker), `ha_ui_walk_save.py` (the
  whole road to «Save» on a throwaway dashboard it removes afterwards),
  `ha_ui_inspect.py` (what the page holds and logged; measuring boxes and
  computed styles).

## T7 — Prove an installation

- **Problem**: say that the house runs exactly what was reviewed.
- **Method**: compare the installed files with the checkout one by one,
  with the same sort order on both sides (`LC_ALL=C` — BusyBox and the
  desktop sort differently, and a single checksum of a whole list can
  differ for the sort order alone); see that the index page names the
  module at the new address; count the log lines about the component; see
  the accounts read again after the restart.
- **Gives**: an installation proof that survived two real installs.
- **Limits**: it reads the house (rule 3: read-only, and anything heavier
  needs the owner's go), and it runs inside the house's container — the
  keeper runs it, through `rtk proxy ssh`. The config entries are not part
  of the proof (rule 5): the entities and the served module carry the
  proof instead.
- **Script**: `ha_install_proof.py` — run inside the container, prints
  counts, status codes, and sizes only.

## T8 — Show a design choice before building

- **Problem**: let the owner choose between two looks before any of them is
  built.
- **Method**: a small builder writes one HTML page with both proposals, in
  light and dark, with invented data shaped like the real one; the headless
  Chromium renders the per-variant pages to pictures; a page with a
  light/dark switch shows them in a chat.
- **Limits**: invented data only — a design preview never needs real
  numbers, so it is safe for a worker. It decides looks, not behavior.
- **Script**: `ha_card_mockups.py` (`mock` builds the two-proposal pages;
  `page` assembles a light/dark toggle page from given pictures, the shape
  used to show real shots too).
