#!/usr/bin/env bash
# Render a card outside a browser, with the copy's real data (technique T5):
# the module the copy serves, the real registries and states, a made-up hass
# object, and headless Chromium pictures in light and dark.
#
# The files fetched here hold real values: the registries and states JSON and
# the full screenshots are deleted before the script exits (rule 6). The
# trimmed pictures keep real values too — look at them, then delete them.
#
# The copy is addressed by HL_BASE (default http://localhost:8123); its test
# credentials come from HL_USER and HL_PASS (rule 2). A loopback address only:
# this script never signs in anywhere else (rules 3 and 4).
#
# Usage:
#   ha_card_offline_shot.sh --in-container "docker exec -i ha-local-mycopy" \
#     --platform my_domain --card-tag my-card --module /api/my_domain/static/my-card.js \
#     --entity sensor.example_one --entity sensor.example_two [--out DIR] [--theme-only]
#
#   --in-container CMD  command that runs `python3 -` inside the copy's container
#                       (used to read the entity/device registries from .storage;
#                       the config entries are never read — they hold the keys)
#   --platform DOMAIN   the component's platform name in the entity registry
#   --card-tag NAME     the card's custom-element tag
#   --module URL        the URL path the copy serves the card module at
#   --entity ID         an entity the harness shows; repeatable
#   --out DIR           output folder (default: /tmp/ha-card-shot)
#   --help              this text
#
# Needs: python3, a Chromium/Chrome (HA_CHROME wins), curl; `convert` from
# ImageMagick trims the pictures when present.
set -euo pipefail

CONTAINER=""
PLATFORM=""
CARD_TAG=""
MODULE=""
OUT="${TMPDIR:-/tmp}/ha-card-shot"
ENTITIES=()

while [ $# -gt 0 ]; do
  case "$1" in
    --in-container) CONTAINER="$2"; shift 2 ;;
    --platform) PLATFORM="$2"; shift 2 ;;
    --card-tag) CARD_TAG="$2"; shift 2 ;;
    --module) MODULE="$2"; shift 2 ;;
    --entity) ENTITIES+=("$2"); shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --help|-h) grep -E '^#( |$)' "$0" | sed 's/^#//'; exit 0 ;;
    *) echo "unknown argument: $1 (see --help)" >&2; exit 2 ;;
  esac
done

: "${HL_USER:?set HL_USER, the user of the test copy}"
: "${HL_PASS:?set HL_PASS - never an argument, never a file inside a repository}"
BASE="${HL_BASE:-http://localhost:8123}"
case "$BASE" in
  http://localhost:*|http://127.0.0.1:*|http://\[::1\]:*) ;;
  *) echo "refusing: HL_BASE must be a loopback copy (rules 3 and 4)" >&2; exit 2 ;;
esac
for required in "CONTAINER:$CONTAINER" "PLATFORM:$PLATFORM" "CARD_TAG:$CARD_TAG" "MODULE:$MODULE"; do
  [ "${required#*:}" ] || { echo "missing --${required%%:*} (see --help)" >&2; exit 2; }
done
[ ${#ENTITIES[@]} -gt 0 ] || { echo "missing --entity (at least one)" >&2; exit 2; }

CHROME="${HA_CHROME:-$(command -v chromium || command -v chromium-browser || command -v google-chrome || true)}"
[ -n "$CHROME" ] || { echo "no Chromium found: set HA_CHROME" >&2; exit 2; }

mkdir -p "$OUT"

# --- the registries, read inside the copy's container (no keys there) ---
IFS=' ' read -r -a CONTAINER_CMD <<< "$CONTAINER"
set -f
"${CONTAINER_CMD[@]}" python3 - "$PLATFORM" > "$OUT/registries.json" <<'PY'
import json, sys
platform = sys.argv[1]
er = json.load(open('/config/.storage/core.entity_registry'))['data']['entities']
dr = json.load(open('/config/.storage/core.device_registry'))['data']['devices']
ents = [e for e in er if e.get('platform') == platform]
ids = {e.get('device_id') for e in ents}
devs = [{k: d.get(k) for k in ('id', 'name', 'name_by_user', 'manufacturer', 'model', 'disabled_by')} for d in dr if d.get('id') in ids]
print(json.dumps({'entities': [{k: e.get(k) for k in ('entity_id', 'device_id', 'platform', 'translation_key', 'disabled_by')} for e in ents], 'devices': devs}))
PY
set +f
echo "registry: $(python3 -c "import json; d=json.load(open('$OUT/registries.json')); print(len(d['entities']), 'entities,', len(d['devices']), 'devices')")"

# --- the states, read by API with the test user's session ---
python3 - "$BASE" "$OUT/states.json" "$OUT/registries.json" <<'PY'
import json, os, sys, urllib.parse, urllib.request
base, target, registry_path = sys.argv[1], sys.argv[2], sys.argv[3]
client = "https://example.com"

def call(path, data=None, token=None, form=False):
    headers = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json"}
    body = None
    if data is not None:
        body = (urllib.parse.urlencode(data) if form else json.dumps(data)).encode()
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(base + path, data=body, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode())

flow = call("/auth/login_flow", {"client_id": client, "handler": ["homeassistant", None], "redirect_uri": client + "/cb"})
step = call("/auth/login_flow/" + flow["flow_id"], {"client_id": client, "username": os.environ["HL_USER"], "password": os.environ["HL_PASS"]})
token = call("/auth/token", {"grant_type": "authorization_code", "client_id": client, "code": step["result"]}, form=True)["access_token"]
wanted = {item["entity_id"] for item in json.load(open(registry_path, encoding="utf-8"))["entities"]}
states = {}
for state in call("/api/states", token=token):
    if state["entity_id"] in wanted:
        states[state["entity_id"]] = {"state": state["state"], "attributes": state["attributes"]}
with open(target, "w", encoding="utf-8") as handle:
    json.dump(states, handle)
print("states written:", len(states), "of", len(wanted))
PY

# --- the module the copy serves ---
curl -sS -m 20 -o "$OUT/card.js" "$BASE$MODULE"
echo "module: $(wc -c < "$OUT/card.js") bytes"

# --- the harness page: the real module with a made-up hass object ---
ENTITIES_JS=$(python3 -c "import json,sys; print(json.dumps(sys.argv[1:]))" "${ENTITIES[@]}")
cat > "$OUT/harness.html" <<HTML
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>card harness</title>
<style>
  html { font-family: Roboto, "Noto Sans", system-ui, sans-serif; font-size: 14px; }
  html.light { background: #fafafa; color: #212121;
    --primary-text-color: #212121; --secondary-text-color: #616161; --card-background-color: #ffffff;
    --divider-color: rgba(0,0,0,0.12); --secondary-background-color: #e5e5e5;
    --success-color: #43a047; --warning-color: #ffa600; --error-color: #db4437; }
  html.dark { background: #111111; color: #e1e1e1;
    --primary-text-color: #e1e1e1; --secondary-text-color: #9b9b9b; --card-background-color: #1c1c1c;
    --divider-color: rgba(255,255,255,0.12); --secondary-background-color: #2b2b2b;
    --success-color: #43a047; --warning-color: #ffa600; --error-color: #db4437; }
  body { margin: 0; }
  .page { padding: 16px; }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; max-width: 1000px; }
  $CARD_TAG { display: block; }
</style>
</head>
<body>
<div class="page"><div class="grid" id="grid"></div></div>
<script type="module">
  const theme = (location.hash || "#light").slice(1);
  document.documentElement.classList.add(theme === "dark" ? "dark" : "light");
  await import("./card.js");
  const [registries, states] = await Promise.all([
    fetch("./registries.json").then((r) => r.json()),
    fetch("./states.json").then((r) => r.json()),
  ]);
  const hass = {
    locale: { language: "en" }, config: { time_zone: "UTC" },
    states,
    entities: Object.fromEntries(registries.entities.map((e) => [e.entity_id, e])),
    devices: Object.fromEntries(registries.devices.map((d) => [d.id, d])),
  };
  const picks = $ENTITIES_JS;
  const grid = document.getElementById("grid");
  for (const entity of picks) {
    const card = document.createElement("$CARD_TAG");
    card.setConfig({ type: "custom:$CARD_TAG", entity });
    card.hass = hass;
    grid.appendChild(card);
  }
  await new Promise((resolve) => setTimeout(resolve, 400));
  document.title = "ready " + grid.children.length;
</script>
</body>
</html>
HTML

# --- serve the folder on a loopback port, screenshot both themes ---
PORT=8765
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$OUT" >/dev/null 2>&1 &
SRV=$!
trap 'kill "$SRV" 2>/dev/null || true; rm -f "$OUT/registries.json" "$OUT/states.json" "$OUT/real-light-full.png" "$OUT/real-dark-full.png"' EXIT
for _ in $(seq 1 20); do
  curl -s -m 2 -o /dev/null "http://127.0.0.1:$PORT/harness.html" && break
  sleep 0.5
done
for theme in light dark; do
  "$CHROME" --headless --no-sandbox --hide-scrollbars --force-device-scale-factor=2 --window-size=1032,820 \
    --virtual-time-budget=5000 --screenshot="$OUT/real-$theme-full.png" "http://127.0.0.1:$PORT/harness.html#$theme" >/dev/null 2>&1
  if command -v convert >/dev/null 2>&1; then
    if [ "$theme" = light ]; then BG='#fafafa'; else BG='#111111'; fi
    convert "$OUT/real-$theme-full.png" -background "$BG" -gravity North -trim -bordercolor "$BG" -border 24 "$OUT/real-$theme.png" 2>/dev/null
    identify -format "%f %wx%h\n" "$OUT/real-$theme.png" 2>/dev/null || true
  else
    cp "$OUT/real-$theme-full.png" "$OUT/real-$theme.png"
  fi
done

echo "pictures: $OUT/real-light.png $OUT/real-dark.png"
echo "deleted now: registries.json, states.json, the full screenshots (rule 6)"
echo "the remaining pictures hold real values: delete them after use"
