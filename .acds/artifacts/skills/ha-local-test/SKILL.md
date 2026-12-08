# Local UAT with ha-local

Run GiroMilano inside a real Home Assistant — the config flow, the stop search,
the card, the more-info view, the blueprint — at the exact version production
runs.

## When to use
- A change touches something pytest cannot see: the config flow, the
  cookie-fallback client, the Lovelace card, or the proximity blueprint.
- You want to watch the fast-update polling behaviour against the real API.
- A bug reproduces in real HA but not under
  `pytest-homeassistant-custom-component`.

Do not reach for this to run the unit tests — `ha-local test` boots a container
and is far slower than `pytest`. Reach for it when the question is "does this
work in a real Home Assistant", which is the question unit tests cannot answer.

## Workflow

### 1. Resolve the tool

```bash
HA=/home/key/Dev/Private/homeassistant/homeassistant-components-dev/ha-local
cd /home/key/Dev/Private/homeassistant/giromilano     # the engine resolves the repo from the CWD
[ -x "$HA" ] || { echo "no ha-local at $HA — no live UAT"; exit 1; }
"$HA" status giromilano
```

Probe before you drive: on a machine without the engine the rest of these
commands fail as `command not found`, which reads like a broken component rather
than a missing tool.

`ha-local` is **not** on `PATH` here — there is no `~/.local/bin/ha-local`
symlink, so `command -v ha-local` fails. Use the absolute path. Run it from the
repo root: `resolve` looks for `custom_components/*/manifest.json` above the
CWD, and this repo has no `hadev.yaml`.

The HA version is pinned by `../ha-config/.work/prod-version`, **not** by
anything in this repo or by `meta.json` — read it there to know what you tested.

### 2. Bring it up — once per session

```bash
"$HA" up --wait
```

First run pulls the image and boots HA: allow a minute or two. It pins the
container to prod's HA version, so "works here" means "works there". Errors here
are mount problems, not component problems — read them literally.

`cmd/run` is this block as a repo script: it probes for the engine and then runs
`up --wait`, `url` and `logs --errors --component-filter giromilano`. Pass a seed
name when the instance's config dir is empty (`cmd/run test`); it forwards to
`--seed`.

### 3. Onboard by hand — once, ever

```bash
"$HA" url        # http://localhost:8124  (this instance is 8124, not 8123)
```

Create the HA account, then add the GiroMilano integration. It searches the stop
and sets the entry up **anonymously**: no account, token or cookie is involved.
The cookie step only appears if the Akamai edge rejects the anonymous call, and
it is paste-in — there is no `validate_cookie` call; the flow simply re-runs the
search with the cookie attached.

> If you do get the cookie prompt: log into giromilano.atm.it, open devtools →
> Application → Cookies, copy the session cookie value, paste it. That is the
> only manual step, and it exists only for the blocked case.

**This step is manual and stays manual** — it is a config-flow integration, so a
hand-created entry is the only honest way to exercise it.

That entry lives in the persisted config dir, so it survives `down`, `up` and
`restart`. You do this once, not once per run. A seed (`seed --save NAME` on an
onboarded instance, then `up --seed NAME`) saves redoing the *instance* setup —
it captures `auth`, `onboarding`, `person`, `http` and `lovelace_dashboards` —
but not `core.config_entries`, so the GiroMilano entry is still added by hand.

### 4. The card needs no setup

The integration serves and auto-loads its own card: `frontend.py` registers a
static path for `/giromilano/giromilano-card.js` and hands it to
`frontend.add_extra_js_url`. There is **no Lovelace resource to add**, and
`.storage/lovelace_resources` is expected to be absent (it was, before this
existed, which is exactly why the card never showed up).

Verify it loaded:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8124/giromilano/giromilano-card.js   # → 200
```

Static paths registered through the http component are not auth-gated, so the
curl works without a session. That URL **404s until a config entry exists** —
the route is registered from `async_setup_entry`, so an instance whose config
was purged or freshly seeded serves nothing until the integration is added
again. A 404 here on a re-onboarded instance is expected, not a regression.

In the browser, check the console for
`customElements.get('giromilano-card')` and the Network tab for
`/giromilano/giromilano-card.js?v=<version>`. Then add "GiroMilano Card" from
the picker, or a manual card with `type: custom:giromilano-card` and
`stop: sensor.<stop>` to render every line at the stop.

The module URL is version-busted, and the frontend caches its rendered index in
process, so **hard-reload the page after an upgrade** — a new version does not
need an HA restart, just a page load.

### 5. Iterate

```bash
# edit custom_components/giromilano/*.py or frontend/giromilano-card.js
"$HA" restart      # re-imports the component; the config entry survives
```

The component directory is bind-mounted, so a restart is a fresh Python process
reading your edit — no rebuild, no recreate. For a card-only change, hard-reload
the browser; the `.js` is served from disk.

Changing a mount (adding or removing a `www/community/<name>/` directory, say)
changes the generated compose, and `restart` then warns twice — "the generated
compose changed (mounts, port or version)" and "the running container is stale —
use 'ha-local up' instead" — but it is **advisory**: the restart still happens and
exits 0, leaving the container on its old mounts. Run `"$HA" up` to reconcile it;
that leaves `${STATE_DIR}/config` — and therefore `.storage`, the config entries
and your dashboards — intact.

Deleting a mounted directory does not by itself drop the mount: Docker recreates
a missing bind-mount source when it starts the container, so the engine keeps
emitting the mount while the (now empty) directory exists. This repo's `www/`
tree is exactly that today — leftover scaffolding for a card the component now
serves itself.

### 6. Watch it

```bash
"$HA" logs -f                                        # follow
"$HA" logs --errors                                  # ERROR/CRITICAL from this boot only
"$HA" logs --errors --component-filter giromilano    # ... yours only
```

`--component-filter` only narrows `--errors` output: on its own,
`logs --component-filter giromilano` prints the whole log. `--component PATH` is
a different flag (the component repo root) and is not what you want here.

## Principles

- **`up` preserves the config entry.** The config dir is a bind mount, so
  recreating the container keeps `.storage`, the entries and the zone. Only
  `down --purge` and `up --fresh` destroy them. `restart` is the faster loop for
  Python-only edits — it re-imports the component without a recreate. Reach for
  `up` when mounts changed, and treat its staleness warning as the marker that
  you should have.
- **The vendor API is real.** The polling client talks to the live GiroMilano
  service, so UAT here consumes real requests. Anonymous access being blocked is
  the most likely failure, and it looks like a broken component.
- **Scope every claim to this boot.** Log output is filtered to the current
  container start, so a clean report means this run was clean — not that the
  buffer happens to be empty.
- **Container noise is not your bug.** `default_config` pulls bluetooth, usb,
  cloud and zeroconf, none of which can work in a bridge-networked container.
  Only component-scoped errors are yours.
- **Unit tests run host-side.** `pytest-homeassistant-custom-component` pins its
  own HA; running it in the container would fight the prod-version pin. Keep the
  two separate: `.venv/bin/python -m pytest` on the host.
- **There is no JS test infrastructure.** No `package.json`, no test runner. The
  card is verified by `node --check
  custom_components/giromilano/frontend/giromilano-card.js` for syntax, by the
  asset-contract assertions in `tests/test_frontend.py`, and by hand in the
  browser. Say that plainly rather than implying test coverage.

## Anti-patterns

- **`ha-local down --purge` / `ha-local up --fresh`.** Both delete the persisted
  `/config` — the config entries, the zone, and any dashboard you built while
  testing. `--purge` needs `--yes`; `--fresh` renames the old dir aside. There is
  no undo.
- **Home Assistant straight from the dev venv.** The venv is months behind prod
  (2026.2.3 against 2026.8.1) and has no `hass_frontend` wheel, so the card
  cannot load there at all. `cmd/run` used to start Home Assistant that way from
  a `config/` inside the repo; it now drives ha-local, and a `hass --config ...`
  one-liner is not an equivalent substitute for this skill.
- **Editing files inside `.local/state/ha-local/.../config/`.** The component
  lives in the repo. The state dir is HA's runtime, regenerated and disposable.
- **Registering the card by hand in Lovelace → Resources.** It is loaded by the
  integration now. A leftover
  `/local/community/giromilano/giromilano-card.js` entry points at a file that no
  longer exists, and the module behind it would be a stale copy.
- **Building a venv from `requirements.test.txt` to "match" the container.** Its
  pin is years behind prod and would poison the env. `ha-local test` prints the
  HA version it actually tests against — read that line.
- **Assuming a green `up` means the integration loaded.** HA stays up, looking
  healthy, with zero entities when setup fails. Check `logs --errors` for
  `Setup failed for custom_components.`.

## Troubleshooting

| symptom | cause |
|---|---|
| `production HA version unknown` | no `ha-config/.work/prod-version`; run `ha-config/bin/ha-pull` |
| `ha-local: command not found` | it is not on `PATH`; use the absolute path in step 1 |
| config flow rejects the cookie | cookie expired; harvest a fresh one (only reachable when the edge blocks anonymous access) |
| integration not in the Add Integration list | `Setup failed for custom_components.` in the log |
| card missing in the picker | the module did not load: check the Network tab for `/giromilano/giromilano-card.js`, and the browser console for an error; a 404 with no config entry is expected |
| no GiroMilano entities after a purge or reseed | the integration is added by hand; seeds carry auth, not `core.config_entries` |
| card shows old behaviour after an upgrade | hard-reload: the module URL is version-busted and the index is cached in-process |
| stop search returns nothing | the query is the vendor's search term, not your stop code |
| sensors never update | check `logs --errors`; the vendor API may be blocking anonymous access |
| `restart` warns "the running container is stale" | a mount/port/version changed; advisory — run `up` |
| edits not taking effect | `restart` for Python, hard-reload for the card; `up` if mounts changed |
