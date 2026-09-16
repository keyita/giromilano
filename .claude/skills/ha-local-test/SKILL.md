# Local UAT with ha-local

Run GiroMilano inside a real Home Assistant — the config flow, the stop search,
the card, the blueprint — at the exact version production runs.

## When to use
- A change touches something pytest cannot see: the config flow, the
  cookie-authenticated client, the Lovelace card, or the proximity blueprint.
- You want to watch the fast-update polling behaviour against the real API.
- A bug reproduces in real HA but not under
  `pytest-homeassistant-custom-component`.

Do not reach for this to run the unit tests — `ha-local test` boots a container
and is far slower than `pytest`. Reach for it when the question is "does this
work in a real Home Assistant", which is the question unit tests cannot answer.

## Workflow

### 1. Resolve the tool

```bash
command -v ha-local || ls ../homeassistant-components-dev/ha-local
```

The symlink (`~/.local/bin/ha-local`) is the supported install. The sibling path
is the fallback and breaks if the engine repo is renamed.

### 2. Bring it up — once per session

```bash
ha-local up --wait
```

First run pulls the image and boots HA: allow a minute or two. It pins the
container to prod's HA version, so "works here" means "works there". Errors
here are mount problems, not component problems — read them literally.

### 3. Onboard by hand — once, ever

```bash
ha-local url        # http://localhost:8123
```

Create the HA account, then add the GiroMilano integration. It asks for a
**session cookie**, and there is no way around harvesting one by hand:

1. Log into the GiroMilano site in a browser.
2. Open devtools → Application → Cookies, copy the session cookie value.
3. Paste it into the config flow.

The flow then validates the cookie with a live API call, searches for your stop,
and creates the entry. **This step is manual and stays manual** — it is a
config-flow integration, so a hand-created entry is the only honest way to
exercise it, and the vendor session cannot be minted for you.

That entry lives in the persisted config dir, so it survives `down`, `up` and
`restart`. You do this once, not once per run.

### 4. Register the card — once, ever

The integration does **not** register its own Lovelace resource. In
Settings → Dashboards → Resources, add:

```
/local/community/giromilano/giromilano-card.js    JavaScript module
```

Then add a manual card with `type: custom:giromilano-card` and an `entities:`
list of the stop sensors you want shown. The card is display-only — it reads
`hass.states` for the entity ids you give it and calls no services.

### 5. Iterate

```bash
# edit custom_components/giromilano/*.py or the card .js
ha-local restart      # re-imports the component; the config entry survives
```

The component directory is bind-mounted, so a restart is a fresh Python process
reading your edit — no rebuild, no recreate. For a card-only change, reload the
browser; the `.js` is served from disk.

### 6. Watch it

```bash
ha-local logs -f                  # follow
ha-local logs --errors            # ERROR/CRITICAL from this boot only
ha-local logs --component giromilano
```

## Principles

- **Restart over recreate.** `restart` preserves the config entry; `up` after a
  mount change may not. Reach for `restart` by default.
- **The vendor API is real.** `validate_cookie` and the polling client talk to
  the live GiroMilano service, so UAT here consumes your real session. An
  expired cookie is the single most likely failure, and it looks like a broken
  component.
- **Scope every claim to this boot.** Log output is filtered to the current
  container start, so a clean report means this run was clean — not that the
  buffer happens to be empty.
- **Container noise is not your bug.** `default_config` pulls bluetooth, usb,
  cloud and zeroconf, none of which can work in a bridge-networked container.
  Only component-scoped errors are yours.
- **Unit tests run host-side.** `pytest-homeassistant-custom-component` pins its
  own HA; running it in the container would fight the prod-version pin. Keep the
  two separate.

## Anti-patterns

- **`ha-local down --purge` / `ha-local up --fresh`.** Both delete the persisted
  `/config`, including the config entry and the card resource you set up by
  hand — and with it the cookie, so you are back to devtools. `--purge` needs
  `--yes`; `--fresh` renames the old dir aside. There is no undo.
- **`cmd/run`.** The venv's `hass` is months behind prod and mounts exactly one
  component. It answers a different question than this skill does; prefer
  `ha-local up`.
- **Editing files inside `.local/state/ha-local/.../config/`.** The component
  lives in the repo. The state dir is HA's runtime, regenerated and disposable.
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
| config flow rejects the cookie | cookie expired; harvest a fresh one |
| integration not in the Add Integration list | `Setup failed for custom_components.` in the log |
| card missing in the picker | resource not added, or the URL is not the `/local/community/...` path |
| stop search returns nothing | the query is the vendor's search term, not your stop code |
| sensors never update | check `logs --errors`; the vendor API may be rejecting the session |
| edits not taking effect | `ha-local restart`; if mounts changed, `up` (restart warns you) |
