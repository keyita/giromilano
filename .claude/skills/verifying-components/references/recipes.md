# Recipes

The scripts that were dropped from this skill — the provider probes and one
integration's comparison rules — survive as recipes, because the reusable
part of each is a pattern, not a file. Every value in these examples is
invented; the rules of SKILL.md apply to all of them.

## Recipe 1 — Probe a provider inside the container that holds the key (T1)

The key never travels; the probe does.

```bash
# the coordinator, on the machine that keeps the container; never a worker
rtk proxy ssh root@keep-host 'docker exec -i <key-container> python3 -' < probe.py
```

```python
# probe.py — goes in by stdin; prints shapes, never values
import json, os, urllib.request

def get(url, key, bearer=True):
    headers = {"Accept": "application/json"}
    headers["Authorization"] = ("Bearer " + key.strip()) if bearer else key.strip()
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=15) as r:
        return json.loads(r.read().decode())

quota = get("https://api.example-provider.test/v1/usage", os.environ["EXAMPLE_API_KEY"], bearer=False)
for limit in quota["data"]["limits"]:
    print("limit unit:", limit.get("unit"), "| fields:", sorted(limit))
# describe by name, count and shape; never print an amount or an identifier
```

Rules of the shape: the key is read from the container's own environment;
the output names variables, counts, and fields; identifiers and amounts are
described by type and format (`"a decimal number"`, `"list of 4"`, `"an
RFC3339 instant"`). The probe is per-provider — write a new one for each
provider's endpoints, and throw it away when the shapes are learned.

## Recipe 2 — Write an integration's comparison rules (T4)

The same-moment skeleton (`scripts/ha_same_moment_compare.py`) owns the
freshness loop and the verdict printer; your integration owns the rules.
Give the skeleton a rules module — a Python file with:

```python
# rules_giromilano_example.py — invented names, the real shape
# accounts: (account name, marker substring) — the marker is the entity
# whose newest row moves at every poll of that account
ACCOUNTS = (
    ("giromilano_pass", "ultimo_aggiornamento"),
)

def checks(account, entities, direct):
    """Return [(label, our_value, provider_value, tolerance), ...].

    `entities` is {entity_id: {state, attributes, ts}} from the recorder
    read; `direct` is whatever --provider-read printed (JSON, opaque here).
    Values may be numbers or None; the skeleton turns them into verdicts.
    """
    row = next(item for eid, item in entities.items()
               if account in eid and "saldo" in eid)
    return [
        ("credit balance", row["state"], direct["balance"], 0.011),
        ("expires at", row["attributes"].get("expires"),
         direct["expires_epoch_ms"], 1500),
    ]
```

Run it as the coordinator, with the two read commands:

```bash
python3 scripts/ha_same_moment_compare.py \
  --rules rules_giromilano_example.py \
  --ha-read "python3 scripts/ha_recorder_read.py --via 'rtk proxy ssh …' --json --keeper-go" \
  --provider-read "ssh … 'docker exec -i <key-container> python3 -' < probe.py" \
  --fresh-seconds 45 --deadline-seconds 540
```

Rules of the shape: keep every tolerance explicit and per-value; mark
`unknown`/`unavailable` as `None`, never as zero; let the skeleton do all
printing — it prints verdicts with types and formats, never amounts
(rule 6).

## Recipe 3 — Prepare a fresh copy by onboarding over REST (T2)

A copy made with `ha-local up` starts at the onboarding screen. Create its
first user without a browser, with the credentials from the environment
(rule 2). On Home Assistant 2026.12 the onboarding endpoints demand the
`client_id` of the login-flow dance too — `integration` also demands the
`redirect_uri` — and every step but the first wants the `Authorization:
Bearer` header carrying the token exchanged from the previous step's
`auth_code`:

```bash
curl -s -X POST "$HL_BASE/api/onboarding/users" \
  -H 'Content-Type: application/json' \
  -d "{\"name\":\"prove\",\"username\":\"$HL_USER\",\"password\":\"$HL_PASS\",\"language\":\"en\",\"client_id\":\"https://example.com\"}"
# → {"auth_code": "…"} — exchange it at /auth/token like a login code

curl -s -X POST "$HL_BASE/api/onboarding/core_config" -H "Authorization: Bearer $TOKEN" …
curl -s -X POST "$HL_BASE/api/onboarding/analytics"    -H "Authorization: Bearer $TOKEN" -d '{}'
curl -s -X POST "$HL_BASE/api/onboarding/integration"  -H "Authorization: Bearer $TOKEN" \
  -d '{"client_id":"https://example.com","redirect_uri":"https://example.com/cb"}'
```

Skip no step: until `integration` completes, a signed-in page keeps
showing the onboarding «All set!» screen instead of the dashboard — a
write that succeeds is not a result here either. Then sign in with the
`login_flow` dance of T2 — `scripts/ha_local_api.py` and the `ha_ui_*`
scripts do it for you from the same environment variables.

After onboarding, set the copy's language with `config/core/update` (the
WebSocket command in `scripts/ha_local_ws.py language`); onboarding's
`language` names only the areas, and entity names follow only after a
restart of the copy.

## Recipe 4 — The card harness, by hand (T5)

`scripts/ha_card_offline_shot.sh` generates the harness page; this is what
it writes, for reading and adapting. The card is a custom element: give it
a config and a made-up `hass` object, and it renders anywhere.

```html
<script type="module">
  await import("./your-card.js");            // downloaded from the copy
  const registries = await (await fetch("./registries.json")).json();
  const states     = await (await fetch("./states.json")).json();
  const hass = {
    locale: { language: "en" }, config: { time_zone: "UTC" },
    states,
    entities: Object.fromEntries(registries.entities.map(e => [e.entity_id, e])),
    devices:  Object.fromEntries(registries.devices.map(d => [d.id, d])),
  };
  const card = document.createElement("your-card");
  card.setConfig({ type: "custom:your-card", entity: "sensor.example_one" });
  card.hass = hass;
  document.body.appendChild(card);
</script>
```

Invented data for a worker's run: write `registries.json` and
`states.json` by hand with made-up entities. Real data is the
coordinator's variant, and then the delete-after-use rule (rule 6) binds.
