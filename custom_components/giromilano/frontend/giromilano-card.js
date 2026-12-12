/**
 * GiroMilano ATM — Lovelace card and rich more-info view.
 *
 * Both elements are plain custom elements on purpose: importing Home Assistant's
 * internal lit bundle would tie this file to an undocumented, hashed chunk URL
 * that changes between releases.
 *
 * The file is served by the integration and loaded automatically through
 * frontend.add_extra_js_url, so no Lovelace resource needs to be registered by
 * hand.
 */

const CARD_TAG = "giromilano-card";
const MORE_INFO_TAG = "giromilano-more-info";
const NO_DATA = "—";
const COUNTDOWN = /\d+\s*min/i;

const STYLES = `
  :host { display: block; }
  .stop-header { margin-bottom: 4px; }
  .stop-name { font-size: 1.1rem; font-weight: 500; color: var(--primary-text-color); }
  .stop-meta, .cadence {
    font-size: 0.8rem; color: var(--secondary-text-color);
    display: block; line-height: 1.5;
  }
  .lines { margin-top: 8px; }
  .line-row {
    display: flex; align-items: center; gap: 8px;
    padding: 6px 4px; border-radius: 6px;
    border-bottom: 1px solid var(--divider-color);
  }
  .line-row:last-child { border-bottom: none; }
  .line-row.clickable { cursor: pointer; }
  .line-row.clickable:hover { background: var(--secondary-background-color); }
  .badge {
    flex: 0 0 auto; min-width: 2.2em; text-align: center;
    padding: 2px 6px; border-radius: 4px; font-weight: 600; font-size: 0.85rem;
    background: var(--primary-color); color: var(--text-primary-color, #fff);
  }
  .line-desc {
    flex: 1 1 auto; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    font-size: 0.9rem; color: var(--primary-text-color);
  }
  .wait { flex: 0 0 auto; font-weight: 600; font-size: 0.95rem; color: var(--primary-text-color); }
  .wait.prose { font-weight: 400; color: var(--secondary-text-color); }
  .wait.none { color: var(--disabled-text-color); font-weight: 400; }
  .alert { color: var(--warning-color, #ff9800); font-weight: 700; }
  .link { color: var(--primary-color); text-decoration: none; font-size: 0.8rem; }
  .bulletins { margin-top: 12px; }
  .bulletin { padding: 8px 0; border-top: 1px solid var(--divider-color); }
  .bulletin-title { font-weight: 600; font-size: 0.9rem; color: var(--primary-text-color); }
  .bulletin-dates { font-size: 0.75rem; color: var(--secondary-text-color); display: block; }
  .bulletin-body {
    font-size: 0.85rem; color: var(--primary-text-color);
    white-space: pre-wrap; margin-top: 4px;
  }
  .bulletin-lines { font-size: 0.75rem; color: var(--secondary-text-color); }
  .missing { margin-top: 8px; font-size: 0.8rem; color: var(--warning-color, #ff9800); }
  .unavailable { color: var(--secondary-text-color); font-size: 0.9rem; }
  .toolbar { margin-top: 12px; display: flex; gap: 8px; }
  button {
    font: inherit; font-size: 0.85rem; cursor: pointer; padding: 4px 12px;
    border-radius: 6px; border: 1px solid var(--divider-color);
    background: var(--card-background-color); color: var(--primary-color);
  }
  .error { color: var(--error-color); font-size: 0.85rem; }
`;

/** Create an element, setting text through textContent so vendor data can
 *  never be interpreted as markup. */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

/** The https href for API-supplied link data, or null when unusable.
 *
 * BookletUrl arrives straight from the ATM response, so it is untrusted
 * input: a value that does not parse as a URL, or that resolves to
 * anything but https (say, "javascript:..."), must never reach an href.
 */
function httpsUrl(value) {
  try {
    const url = new URL(value, location.href);
    return url.protocol === "https:" ? url.href : null;
  } catch {
    return null;
  }
}

/**
 * Whether the API gave a countdown rather than answering in words.
 *
 * Mirrors the test in sensor.py's wait_display(): "in arrivo" carries minutes = 0
 * so that its state stays numeric and trackable, but on screen the words win.
 */
function isCountdown(line) {
  return (
    line.minutes !== null &&
    line.minutes !== undefined &&
    COUNTDOWN.test(line.wait_message || "")
  );
}

/** Wait text for a line-shaped object, mirroring wait_display() in sensor.py. */
function waitText(line) {
  if (isCountdown(line)) return `${line.minutes} min`;
  if (line.wait_message) return String(line.wait_message);
  return NO_DATA;
}

/** Style for the wait cell: a countdown bold, the vendor's words muted. */
function waitClass(line) {
  if (isCountdown(line)) return "wait";
  return line.wait_message ? "wait prose" : "wait none";
}

/** Compact "how long ago" for an ISO timestamp. */
function ageText(iso) {
  if (!iso) return "never";
  const then = Date.parse(iso);
  if (Number.isNaN(then)) return "unknown";
  const seconds = Math.max(0, Math.round((Date.now() - then) / 1000));
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  return `${Math.round(minutes / 60)}h ago`;
}

/** "updated 2m ago · every 300s · fast mode" */
function cadenceText(attributes) {
  const parts = [`updated ${ageText(attributes.last_update)}`];
  if (attributes.refresh_interval !== undefined && attributes.refresh_interval !== null) {
    parts.push(`every ${attributes.refresh_interval}s`);
  } else if (attributes.polling_active === false) {
    // No tick is armed at all, so there is no interval to print.
    parts.push("polling paused");
  }
  if (attributes.fast_mode) parts.push("fast mode");
  return parts.join(" · ");
}

/** Entity names the card looks up in the registry, as the platforms set them. */
const POLLING_ACTIVE_NAME = "Polling active";
const LAST_UPDATE_NAME = "Last update";

/**
 * The same device's entity registered under this original name, if any.
 *
 * `original_name` survives a user renaming the entity, which is the point: the
 * card has to find the diagnostics by the name the integration gave them.
 */
function findDeviceEntity(hass, entityId, originalName) {
  const registry = (hass && hass.entities) || {};
  const deviceId = registry[entityId] && registry[entityId].device_id;
  if (!deviceId) return null;
  for (const id of Object.keys(registry)) {
    if (registry[id].device_id !== deviceId) continue;
    if (registry[id].original_name !== originalName) continue;
    const state = hass.states && hass.states[id];
    if (state) return state;
  }
  return null;
}

/**
 * Why the stop has no data, read from the entities that keep reporting.
 *
 * A stop goes unavailable for two unrelated reasons — polling is held back by
 * a switch or the daily window, or the API stopped answering — and the stop's
 * own attributes are gone by then, which is exactly when the diagnostics are
 * needed. They are the two entities that stay available through both.
 */
function unavailableReason(hass, stopState) {
  const polling = findDeviceEntity(hass, stopState.entity_id, POLLING_ACTIVE_NAME);
  if (polling && polling.state === "off") {
    const window = polling.attributes || {};
    const { poll_window_start: from, poll_window_until: until } = window;
    return from && until
      ? `Polling is paused — outside the ${from}–${until} window`
      : "Polling is switched off for this stop";
  }
  const lastUpdate = findDeviceEntity(hass, stopState.entity_id, LAST_UPDATE_NAME);
  const last = lastUpdate && lastUpdate.attributes ? lastUpdate.attributes.last_update : null;
  return `No recent data — the last reading was ${ageText(last)}`;
}

/** The unavailable notice: which of the two it is, and a way to try again. */
function buildUnavailableNotice(hass, stopState) {
  const box = el("div", "unavailable");
  box.appendChild(el("div", null, unavailableReason(hass, stopState)));

  const refresh = el("button", null, "Refresh now");
  refresh.addEventListener("click", () => {
    // The last-update sensor is reachable while the stop is not; a refresh
    // asked through it still fetches, even with polling switched off.
    const diagnostics = findDeviceEntity(hass, stopState.entity_id, LAST_UPDATE_NAME);
    hass.callService("homeassistant", "update_entity", {
      entity_id: diagnostics ? diagnostics.entity_id : stopState.entity_id,
    });
  });
  const toolbar = el("div", "toolbar");
  toolbar.appendChild(refresh);
  box.appendChild(toolbar);
  return box;
}

/** Whether a state object is the stop snapshot. */
function isStopState(state) {
  return Boolean(state && state.attributes && state.attributes.lines_data !== undefined);
}

/**
 * Locate the stop snapshot entity for a clicked entity.
 *
 * The registry is used instead of entity ids computed in Python: the stop
 * entity is the device's primary entity, which stays identifiable by its
 * missing name and category even while it is unavailable and its attributes
 * are gone.
 */
function findStopEntity(hass, stateObj) {
  if (!hass || !stateObj) return null;
  if (isStopState(stateObj)) return stateObj;

  const registry = hass.entities || {};
  const deviceId = registry[stateObj.entity_id] && registry[stateObj.entity_id].device_id;
  if (!deviceId) return null;

  let fallback = null;
  for (const entityId of Object.keys(registry)) {
    if (registry[entityId].device_id !== deviceId) continue;
    if (!registry[entityId].entity_category && !registry[entityId].original_name) {
      return hass.states[entityId] || null;
    }
    if (!fallback && isStopState(hass.states[entityId])) fallback = hass.states[entityId];
  }
  return fallback;
}

/** Open the more-info dialog for an entity, crossing the shadow boundary. */
function openMoreInfo(node, entityId) {
  node.dispatchEvent(
    new CustomEvent("hass-more-info", {
      detail: { entityId },
      bubbles: true,
      composed: true,
    })
  );
}

/** One line row. `onOpen` is optional. */
function buildLineRow(line, onOpen) {
  const row = el("div", "line-row" + (onOpen ? " clickable" : ""));
  row.appendChild(el("span", "badge", line.line_code));
  // The destination is where this vehicle is going, which is what a rider is
  // looking for; the line description names both termini in one free-form
  // string. It stays as the fallback for a line the API would not explain.
  const desc = line.destination || line.line_description || "";
  row.appendChild(el("span", "line-desc", desc));
  row.appendChild(el("span", waitClass(line), waitText(line)));
  if (line.has_bulletins) row.appendChild(el("span", "alert", "!"));
  const timetable = httpsUrl(line.timetable_url);
  if (timetable) {
    const link = el("a", "link", "PDF");
    link.href = timetable;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    row.appendChild(link);
  }
  if (onOpen) row.addEventListener("click", onOpen);
  return row;
}

/** Render the shared header block: name, address, cadence. */
function buildHeader(stopState) {
  const attributes = stopState.attributes || {};
  const header = el("div", "stop-header");
  header.appendChild(
    el("div", "stop-name", attributes.stop_description || stopState.attributes.friendly_name)
  );
  const meta = [attributes.stop_address, attributes.municipality]
    .filter(Boolean)
    .join(", ");
  const lineCount = attributes.line_count;
  const parts = [meta];
  if (lineCount !== undefined && lineCount !== null) parts.push(`${lineCount} lines`);
  header.appendChild(el("div", "stop-meta", parts.filter(Boolean).join(" · ")));
  header.appendChild(el("div", "cadence", cadenceText(attributes)));
  return header;
}

/** Render the compact list shared by the card and the degraded more-info view. */
function buildLineList(lines, onOpen) {
  const container = el("div", "lines");
  for (const line of lines) container.appendChild(buildLineRow(line, onOpen));
  return container;
}

class GiroMilanoCard extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  setConfig(config) {
    if (!config || (!config.stop && !config.entities)) {
      throw new Error("Define either 'stop' (a GiroMilano stop entity) or 'entities'");
    }
    this._config = config;
  }

  getCardSize() {
    const rows = this._rowCount();
    return rows + 1;
  }

  _rowCount() {
    if (this._config && this._config.entities) return this._config.entities.length;
    const stopState = this._stopState();
    const lines = stopState && stopState.attributes && stopState.attributes.lines_data;
    return lines ? lines.length : 1;
  }

  _stopState() {
    const config = this._config || {};
    if (config.stop && this._hass) return this._hass.states[config.stop] || null;
    return null;
  }

  _render() {
    if (!this._hass || !this._config) return;

    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      const style = document.createElement("style");
      style.textContent = STYLES;
      this.shadowRoot.appendChild(style);
      this._card = el("ha-card");
      const content = el("div", "card-content");
      content.style.padding = "12px 16px";
      this._body = content;
      this._card.appendChild(content);
      this.shadowRoot.appendChild(this._card);
    }

    // Rebuilt per update rather than patched in place: the row set changes when
    // lines appear or disappear, and the list is small.
    this._body.replaceChildren();
    const config = this._config;

    if (config.entities) {
      for (const entityId of config.entities) {
        const state = this._hass.states[entityId];
        if (!state) continue;
        const attributes = state.attributes || {};
        this._body.appendChild(
          buildLineRow(
            {
              line_code: attributes.line_code,
              line_description: attributes.line_description,
              wait_message: attributes.wait_message,
              minutes: attributes.minutes !== undefined
                ? attributes.minutes
                : Number.isNaN(parseInt(state.state, 10))
                  ? null
                  : parseInt(state.state, 10),
              has_bulletins: Boolean(
                attributes.traffic_bulletins && attributes.traffic_bulletins.length
              ),
              timetable_url: null,
            },
            () => this._openStop()
          )
        );
      }
      return;
    }

    const stopState = this._stopState();
    if (!stopState) {
      this._body.appendChild(el("div", "unavailable", `Entity ${config.stop} not found`));
      return;
    }
    this._body.appendChild(buildHeader(stopState));
    const lines = (stopState.attributes && stopState.attributes.lines_data) || [];
    if (stopState.state === "unavailable") {
      this._body.appendChild(buildUnavailableNotice(this._hass, stopState));
      return;
    }
    this._body.appendChild(buildLineList(lines, () => this._openStop()));
  }

  _openStop() {
    const entityId = this._config.stop || (this._config.entities || [])[0];
    if (entityId) openMoreInfo(this, entityId);
  }

  static getStubConfig(hass) {
    // Prefill with a stop entity when one exists, so the card works on drop.
    const registry = (hass && hass.states) || {};
    for (const entityId of Object.keys(registry)) {
      if (isStopState(registry[entityId])) return { stop: entityId };
    }
    return { stop: "" };
  }
}

class GiroMilanoMoreInfo extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  set stateObj(stateObj) {
    this._stateObj = stateObj;
    this._render();
  }

  _render() {
    if (!this._hass || !this._stateObj) return;

    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      const style = document.createElement("style");
      style.textContent = STYLES;
      this.shadowRoot.appendChild(style);
      this._body = el("div");
      this._body.style.padding = "0 16px 16px";
      this.shadowRoot.appendChild(this._body);
    }

    this._body.replaceChildren();
    const stopState = findStopEntity(this._hass, this._stateObj);
    if (!stopState) {
      this._body.appendChild(
        el("div", "unavailable", this._stateObj.attributes.friendly_name || this._stateObj.entity_id)
      );
      return;
    }
    if (stopState.state === "unavailable") {
      this._body.appendChild(buildUnavailableNotice(this._hass, stopState));
      return;
    }

    const attributes = stopState.attributes || {};
    this._body.appendChild(buildHeader(stopState));
    this._body.appendChild(
      buildLineList(attributes.lines_data || [], () => openMoreInfo(this, stopState.entity_id))
    );

    const bulletins = attributes.traffic_bulletins || [];
    if (bulletins.length) {
      const container = el("div", "bulletins");
      for (const bulletin of bulletins) {
        const item = el("div", "bulletin");
        if (bulletin.title) item.appendChild(el("div", "bulletin-title", bulletin.title));
        const dates = [bulletin.publication_date, bulletin.expiration_date]
          .filter(Boolean)
          .join(" → ");
        if (dates) item.appendChild(el("span", "bulletin-dates", dates));
        if (bulletin.body) item.appendChild(el("div", "bulletin-body", bulletin.body));
        if (bulletin.line_codes && bulletin.line_codes.length) {
          item.appendChild(el("span", "bulletin-lines", `lines ${bulletin.line_codes.join(", ")}`));
        }
        container.appendChild(item);
      }
      this._body.appendChild(container);
    }

    const missing = attributes.missing_lines || [];
    if (missing.length) {
      this._body.appendChild(
        el("div", "missing", `Not currently predicted: ${missing.join(", ")}`)
      );
    }

    const toolbar = el("div", "toolbar");
    const refresh = el("button", null, "Refresh now");
    refresh.addEventListener("click", () => {
      this._hass.callService("homeassistant", "update_entity", {
        entity_id: stopState.entity_id,
      });
    });
    toolbar.appendChild(refresh);
    this._body.appendChild(toolbar);
  }
}

if (!customElements.get(CARD_TAG)) customElements.define(CARD_TAG, GiroMilanoCard);
if (!customElements.get(MORE_INFO_TAG)) {
  customElements.define(MORE_INFO_TAG, GiroMilanoMoreInfo);
}

// Guarded: a leftover manual copy of this file, or a reload of the module,
// must not register the card twice.
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TAG)) {
  window.customCards.push({
    type: CARD_TAG,
    name: "GiroMilano Card",
    description: "ATM Milano departures for one stop, loaded by the integration",
  });
}
