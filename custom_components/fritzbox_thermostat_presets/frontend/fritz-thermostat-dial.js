// Thermostat dial card: Home Assistant's own thermostat card for a climate entity of the AVM
// integration FRITZ!SmartHome, with a small calendar button that opens the weekly schedule
// editor (fritz-thermostat-card) of the same thermostat in a dialog.
// model.js with the same ?v= as this module: a cached copy of an older version cannot meet a newer
// card after an update, and both cards share one instance.
const model = await import(new URL(`./model.js${new URL(import.meta.url).search}`, import.meta.url).href);

const DOMAIN = "fritzbox_thermostat_presets";
const AVM_PLATFORM = "fritzbox";
const CARD_TYPE = "fritz-thermostat-dial";
const EDITOR_TYPE = "fritz-thermostat-dial-editor";
const SCHEDULE_CARD = "fritz-thermostat-card";
const OWN_KEYS = ["type", "schedule_entity"];

const TEXTS = {
  de: {
    schedule: "Wochenplan",
    unsaved: "ungespeicherte Änderungen",
    needSchedule: "Kein Wochenplan gefunden – setze schedule_entity in der Karte",
    needScheduleGroup: "Nicht für jeden Regler der Gruppe einen Wochenplan gefunden – setze schedule_entity in der Karte",
    invalidSchedule: "„{entity}“ ist kein Sensor Zeitplan dieser Integration.",
    missingEntity: "Die Klima-Entität {entity} gibt es nicht.",
    noAvm:
      "Diese Karte zeigt die Klima-Entität der AVM-Integration FRITZ!SmartHome. Ohne sie nutze die Karte custom:fritz-thermostat-card.",
    noHelpers: "Die Thermostat-Karte von Home Assistant ist nicht verfügbar (loadCardHelpers fehlt).",
    close: "Schließen",
    entity: "Thermostat (Klima-Entität der AVM-Integration oder eine Gruppe daraus)",
    schedule_entity: "Sensoren Zeitplan (optional)",
    name: "Name (optional)",
    none: "–",
  },
  en: {
    schedule: "Weekly schedule",
    unsaved: "unsaved changes",
    needSchedule: "No weekly schedule found – set schedule_entity in the card",
    needScheduleGroup: "No weekly schedule found for every thermostat of the group – set schedule_entity in the card",
    invalidSchedule: "\"{entity}\" is not a schedule sensor of this integration.",
    missingEntity: "The climate entity {entity} does not exist.",
    noAvm:
      "This card shows the climate entity of the AVM integration FRITZ!SmartHome. Without it, use the card custom:fritz-thermostat-card.",
    noHelpers: "Home Assistant's thermostat card is not available (loadCardHelpers is missing).",
    close: "Close",
    entity: "Thermostat (climate entity of the AVM integration or a group of them)",
    schedule_entity: "Schedule sensors (optional)",
    name: "Name (optional)",
    none: "–",
  },
};

// mdi calendar-clock, close, information-outline
const ICON_SCHEDULE =
  "M15,13H16.5V15.82L18.94,17.23L18.19,18.53L15,16.69V13M19,8H5V19H9.67C9.24,18.09 9,17.07 9,16A7,7 0 0,1 16,9C17.07,9 18.09,9.24 19,9.67V8M5,21C3.89,21 3,20.1 3,19V5C3,3.89 3.89,3 5,3H6V1H8V3H16V1H18V3H19A2,2 0 0,1 21,5V11.1C22.24,12.36 23,14.09 23,16A7,7 0 0,1 16,23C14.09,23 12.36,22.24 11.1,21H5M16,11.15A4.85,4.85 0 0,0 11.15,16C11.15,18.68 13.32,20.85 16,20.85A4.85,4.85 0 0,0 20.85,16C20.85,13.32 18.68,11.15 16,11.15Z";
const ICON_CLOSE =
  "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z";
const ICON_INFO =
  "M11,9H13V7H11M12,20C7.59,20 4,16.41 4,12C4,7.59 7.59,4 12,4C16.41,4 20,7.59 20,12C20,16.41 16.41,20 12,20M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M11,17H13V11H11V17Z";

const STYLE = `
  /* A sections view gives the card a fixed height: pass it on to Home Assistant's card */
  :host { display: flex; flex-direction: column; height: 100%; position: relative; }
  .host { flex: 1 1 auto; min-height: 0; }
  .host > * { display: block; height: 100%; }
  [hidden] { display: none !important; }
  .schedule {
    position: absolute; top: 0; inset-inline-start: 0; z-index: 1;
    width: 40px; height: 40px; padding: 0; margin: 4px;
    display: grid; place-items: center;
    border: none; border-radius: 50%; background: none; cursor: pointer;
    color: var(--secondary-text-color);
  }
  .schedule:hover:not(:disabled) { background: var(--secondary-background-color, rgba(127, 127, 127, 0.12)); }
  .schedule:focus-visible, .close:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .schedule:disabled { opacity: 0.38; cursor: default; }
  .schedule svg, .close svg, .notice svg { width: 20px; height: 20px; fill: currentColor; }
  .schedule .dot {
    position: absolute; top: 7px; inset-inline-end: 7px; width: 8px; height: 8px; border-radius: 50%;
    background: var(--primary-color); box-shadow: 0 0 0 2px var(--ha-card-background, var(--card-background-color, #fff));
  }
  .hint { margin: 6px 4px 0; font-size: 0.85em; color: var(--secondary-text-color); }
  .notice {
    background: var(--ha-card-background, var(--card-background-color, #fff));
    color: var(--primary-text-color);
    border-radius: var(--ha-card-border-radius, 12px);
    border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    box-shadow: var(--ha-card-box-shadow, none);
    padding: 16px; display: flex; gap: 12px; align-items: flex-start; line-height: 1.45;
  }
  .notice svg { flex: none; color: var(--warning-color, #ffa600); margin-top: 1px; }
  .notice p { margin: 0 0 4px; }
  .notice code { font-family: var(--code-font-family, monospace); font-size: 0.95em; }
  /* The app draws behind the status and navigation bar; Home Assistant names the covered edges */
  dialog {
    --inset-top: var(--safe-area-inset-top, env(safe-area-inset-top, 0px));
    --inset-right: var(--safe-area-inset-right, env(safe-area-inset-right, 0px));
    --inset-bottom: var(--safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
    --inset-left: var(--safe-area-inset-left, env(safe-area-inset-left, 0px));
    width: min(720px, calc(100vw - 32px)); max-width: none;
    max-height: calc(100vh - 32px - var(--inset-top) - var(--inset-bottom));
    padding: 0; border: none; border-radius: var(--ha-card-border-radius, 12px);
    background: var(--card-background-color, var(--ha-card-background, #fff)); color: var(--primary-text-color);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35); overflow: hidden;
  }
  dialog[open] { display: flex; flex-direction: column; }
  dialog::backdrop { background: rgba(0, 0, 0, 0.45); }
  .head { display: flex; align-items: center; gap: 8px; padding: 8px 8px 0 20px; }
  .head h2 { flex: 1; margin: 0; font-size: 1.15em; font-weight: 500; }
  .close {
    width: 40px; height: 40px; padding: 0; display: grid; place-items: center; flex: none;
    border: none; border-radius: 50%; background: none; color: var(--secondary-text-color); cursor: pointer;
  }
  .close:hover { background: var(--secondary-background-color, rgba(127, 127, 127, 0.12)); }
  .body { overflow: auto; overscroll-behavior: contain; }
  .body > * {
    --ha-card-border-width: 0;
    --ha-card-box-shadow: none;
    --ha-card-background: transparent;
  }
  @media (max-width: 600px) {
    dialog {
      width: 100vw; height: 100vh; height: 100dvh; max-height: none; border-radius: 0; margin: 0;
      box-sizing: border-box; padding: var(--inset-top) var(--inset-right) var(--inset-bottom) var(--inset-left);
    }
  }
`;

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fill(text, values = {}) {
  return String(text).replace(/\{(\w+)\}/g, (match, key) => (key in values ? values[key] : match));
}

function icon(path) {
  return `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${path}"></path></svg>`;
}

function languageOf(hass) {
  return (hass?.locale?.language || hass?.language || "en").toLowerCase().startsWith("de") ? "de" : "en";
}

function texts(hass) {
  return TEXTS[languageOf(hass)] || TEXTS.en;
}

/** Schedule sensors of this integration with their device names. */
function scheduleSensors(hass) {
  return Object.values(hass?.entities || {})
    .filter((entry) => entry.platform === DOMAIN && entry.translation_key === "schedule")
    .map((entry) => ({
      entityId: entry.entity_id,
      deviceName: model.deviceName(entry.device_id ? hass.devices?.[entry.device_id] : null),
    }));
}

function avmClimates(hass) {
  return Object.values(hass?.entities || {})
    .filter((entry) => entry.platform === AVM_PLATFORM && entry.entity_id.startsWith("climate.") && entry.entity_id in hass.states)
    .map((entry) => entry.entity_id)
    .sort();
}

/** Climate entities for the editor: those of the AVM integration and groups with one of them. */
function dialClimates(hass) {
  const avm = avmClimates(hass);
  const groups = Object.keys(hass?.states || {})
    .filter((id) => id.startsWith("climate.") && !avm.includes(id))
    .filter((id) => model.groupMembers(hass.states[id].attributes, id).some((member) => avm.includes(member)))
    .sort();
  return [...avm, ...groups];
}

/** schedule_entity as list, whether given as entity id or list. */
function scheduleList(value) {
  return (Array.isArray(value) ? value : [value]).filter((id) => typeof id === "string" && id);
}

// Wait this long before asking again for a unique_id that could not be read
const RETRY_MS = 10000;

// unique_id of registry entries, kept for the page (config/entity_registry/get needs no admin);
// undefined if the request failed
const uniqueIds = new Map();

function uniqueIdOf(hass, entityId) {
  if (!uniqueIds.has(entityId)) {
    uniqueIds.set(
      entityId,
      hass
        .callWS({ type: "config/entity_registry/get", entity_id: entityId })
        .then((entry) => entry?.unique_id ?? null)
        .catch(() => {
          uniqueIds.delete(entityId); // try again later, the name still matches meanwhile
          return undefined;
        }),
    );
  }
  return uniqueIds.get(entityId);
}

// --- Card -----------------------------------------------------------------------------------------

class FritzThermostatDial extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <div class="host"></div>
      <div class="notice" hidden></div>
      <button class="schedule" type="button" hidden>${icon(ICON_SCHEDULE)}<span class="dot" hidden></span></button>
      <div class="hint" hidden></div>
      <dialog aria-labelledby="title">
        <div class="head"><h2 id="title"></h2><button class="close" type="button">${icon(ICON_CLOSE)}</button></div>
        <div class="body"></div>
      </dialog>`;
    const root = this.shadowRoot;
    this._host = root.querySelector(".host");
    this._notice = root.querySelector(".notice");
    this._button = root.querySelector(".schedule");
    this._dot = root.querySelector(".dot");
    this._hint = root.querySelector(".hint");
    this._dialog = root.querySelector("dialog");
    this._body = root.querySelector(".body");
    this._match = { entities: [], reason: "none" };
    this._unsaved = false;
    this._button.addEventListener("click", () => this._open());
    root.querySelector(".close").addEventListener("click", () => this._dialog.close());
    // A click on the backdrop arrives at the dialog element itself, clicks on the content do not
    this._dialog.addEventListener("click", (event) => {
      if (event.target === this._dialog) this._dialog.close();
    });
    this._dialog.addEventListener("close", () => this._closed());
  }

  static getConfigElement() {
    return document.createElement(EDITOR_TYPE);
  }

  static getStubConfig(hass) {
    return { entity: avmClimates(hass)[0] || "" };
  }

  disconnectedCallback() {
    // A dialog that is still open when the view goes away keeps its `open` state, but is no longer
    // modal: the icon would do nothing after the return. Closing keeps the unsaved changes (_closed).
    if (this._dialog.open) this._dialog.close();
  }

  setConfig(config) {
    if (!config || typeof config !== "object") throw new Error("Invalid configuration");
    if (typeof config.entity !== "string") throw new Error("entity (a climate entity of FRITZ!SmartHome) is required");
    const schedule = config.schedule_entity;
    if (schedule !== undefined && typeof schedule !== "string" && !(Array.isArray(schedule) && schedule.every((id) => typeof id === "string"))) {
      throw new Error("schedule_entity must be an entity id or a list of them");
    }
    this._config = config;
    const passthrough = Object.fromEntries(Object.entries(config).filter(([key]) => !OWN_KEYS.includes(key)));
    const key = JSON.stringify(passthrough);
    if (key !== this._passthroughKey) {
      this._passthroughKey = key;
      this._passthrough = passthrough;
      this._dropCard();
    }
    this._matchKey = null;
    if (this._hass) this._update();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._card) this._card.hass = hass;
    // Closed with a draft: a save may still be running, and only the new state tells that it arrived
    if (this._editor && (this._dialog.open || this._unsaved)) this._editor.hass = hass;
    if (this._config) this._update();
  }

  get hass() {
    return this._hass;
  }

  set layout(value) {
    this._layout = value;
    if (this._card) this._card.layout = value;
  }

  get layout() {
    return this._layout;
  }

  set preview(value) {
    this._preview = value;
    if (this._card) this._card.preview = value;
  }

  get preview() {
    return this._preview;
  }

  getCardSize() {
    return this._card?.getCardSize ? this._card.getCardSize() : 7;
  }

  getGridOptions() {
    const options = this._card?.getGridOptions?.() || { columns: 12, rows: "auto", min_columns: 6 };
    if (this._hint.hidden || typeof options.rows !== "number") return options;
    // The hint gets a row of its own: a smaller card would hide its buttons
    return { ...options, rows: options.rows + 1, ...(options.min_rows ? { min_rows: options.min_rows + 1 } : {}) };
  }

  _layoutChanged() {
    this.dispatchEvent(new CustomEvent("card-updated", { bubbles: true, composed: true }));
  }

  _t(key, values) {
    return fill(texts(this._hass)[key] ?? TEXTS.en[key] ?? key, values);
  }

  // --- State ------------------------------------------------------------------------------------

  _update() {
    const entity = this._config.entity;
    const exists = !!entity && !!this._hass.states[entity];
    if (exists) {
      this._notice.hidden = true;
      this._host.hidden = false;
      this._ensureCard();
    } else {
      this._dropCard();
      this._showNotice(entity);
    }
    this._button.hidden = !exists;
    this._resolveSchedule();
    this._renderButton();
  }

  _showNotice(entity) {
    const missing = entity ? `<p>${esc(this._t("missingEntity", { entity: entity }))}</p>` : "";
    const html = `${icon(ICON_INFO)}<div>${missing}<p>${esc(this._t("noAvm"))}</p></div>`;
    if (this._notice.innerHTML !== html) this._notice.innerHTML = html;
    this._notice.hidden = false;
    this._host.hidden = true;
  }

  async _ensureCard() {
    if (this._card || this._building) return;
    if (typeof window.loadCardHelpers !== "function") {
      this._notice.innerHTML = `${icon(ICON_INFO)}<div><p>${esc(this._t("noHelpers"))}</p></div>`;
      this._notice.hidden = false;
      return;
    }
    const key = this._passthroughKey;
    this._building = true;
    try {
      const helpers = await window.loadCardHelpers();
      if (key !== this._passthroughKey || !this._hass?.states[this._config.entity]) return;
      const card = helpers.createCardElement({ type: "thermostat", ...this._passthrough });
      // An error card is replaced once the real element is defined
      card.addEventListener("ll-rebuild", (event) => {
        event.stopPropagation();
        this._dropCard();
        this._update();
      });
      card.hass = this._hass;
      if (this._layout !== undefined) card.layout = this._layout;
      if (this._preview !== undefined) card.preview = this._preview;
      this._card = card;
      this._host.replaceChildren(card);
      // The layout asked for the grid options before the card existed: let it ask again
      window.customElements.whenDefined(card.localName).then(() => {
        if (this._card === card) this._layoutChanged();
      });
    } finally {
      this._building = false;
    }
  }

  _dropCard() {
    this._card = null;
    this._host.replaceChildren();
  }

  /**
   * Find the schedule sensors: one for a thermostat, one per member for a group (attribute
   * entity_id). The AIN needs the unique_id, so this may finish later.
   */
  async _resolveSchedule() {
    const hass = this._hass;
    const entity = this._config.entity;
    const explicit = scheduleList(this._config.schedule_entity);
    const sensors = scheduleSensors(hass);
    const members = model.groupMembers(hass.states[entity]?.attributes, entity);
    this._group = members.length > 0;
    const climates = (this._group ? members : [entity]).map((id) => {
      const entry = hass.entities?.[id];
      return { id, platform: entry?.platform, deviceName: model.deviceName(entry?.device_id ? hass.devices?.[entry.device_id] : null) };
    });
    const key = JSON.stringify([entity, explicit, climates, sensors]);
    const retry = key === this._matchKey;
    if (retry && !(this._retryAt && Date.now() >= this._retryAt)) return;
    this._matchKey = key;
    this._retryAt = null;

    let candidates = sensors.map((sensor) => ({ ...sensor, uniqueId: null }));
    let uniqueIdsOf = climates.map(() => null);
    const avm = climates.filter((climate) => climate.platform === AVM_PLATFORM);
    if (!explicit.length && avm.length) {
      // A retry keeps the current match usable
      this._pending = !retry;
      this._renderButton();
      const [climateIds, sensorIds] = await Promise.all([
        Promise.all(climates.map((climate) => (climate.platform === AVM_PLATFORM ? uniqueIdOf(hass, climate.id) : null))),
        Promise.all(sensors.map((sensor) => uniqueIdOf(hass, sensor.entityId))),
      ]);
      if (key !== this._matchKey) return; // something changed meanwhile
      if ([...climateIds, ...sensorIds].includes(undefined)) this._retryAt = Date.now() + RETRY_MS;
      uniqueIdsOf = climateIds;
      candidates = sensors.map((sensor, index) => ({ ...sensor, uniqueId: sensorIds[index] }));
    }
    this._pending = false;
    this._match = model.matchSchedules({
      explicit,
      climates: climates.map((climate, index) => ({ platform: climate.platform, deviceName: climate.deviceName, uniqueId: uniqueIdsOf[index] })),
      candidates,
    });
    this._renderButton();
  }

  _renderButton() {
    const match = this._match;
    const ready = !this._pending && match.entities.length > 0;
    this._button.disabled = !ready;
    const missing = this._group ? this._t("needScheduleGroup") : this._t("needSchedule");
    let label = ready || this._pending ? this._t("schedule") : missing;
    if (ready && this._unsaved) label += ` – ${this._t("unsaved")}`;
    this._button.setAttribute("aria-label", label);
    this._button.title = label;
    this._dot.hidden = !(ready && this._unsaved);
    const invalid = !this._pending && match.reason === "invalid" && !this._button.hidden;
    const hint = invalid ? this._t("invalidSchedule", { entity: match.invalid }) : "";
    this._hint.textContent = hint;
    if (this._hint.hidden === !hint) return;
    this._hint.hidden = !hint;
    this._layoutChanged();
  }

  // --- Dialog -----------------------------------------------------------------------------------

  async _open() {
    const sensors = this._match.entities;
    if (!sensors.length || this._dialog.open) return;
    if (!customElements.get(SCHEDULE_CARD)) await customElements.whenDefined(SCHEDULE_CARD);
    // Waiting for the card definition can outlast the view: showModal() throws without a document
    if (!this.isConnected) return;
    // Several sensors (a group): one plan and one set of values for all of them
    const config = { entities: [...sensors] };
    if (sensors.length > 1) {
      config.linked = true;
      const title = this._config.name || this._hass.states[this._config.entity]?.attributes?.friendly_name;
      if (title) config.title = String(title);
    }
    const editorKey = JSON.stringify(config);
    if (!this._editor || this._editorKey !== editorKey) {
      this._editor = document.createElement(SCHEDULE_CARD);
      this._editor.setConfig(config);
      this._editor.addEventListener("fritz-unsaved-changed", () => {
        if (!this._dialog.open) this._updateUnsaved();
      });
      this._editorKey = editorKey;
      this._body.replaceChildren(this._editor);
    }
    this.shadowRoot.getElementById("title").textContent = this._t("schedule");
    const close = this.shadowRoot.querySelector(".close");
    close.setAttribute("aria-label", this._t("close"));
    close.title = this._t("close");
    this._dialog.showModal();
    // The schedule card gets hass only while the dialog is open; now with the current state
    this._editor.hass = this._hass;
  }

  _updateUnsaved() {
    this._unsaved = !!this._editor?.hasUnsavedChanges;
    this._renderButton();
  }

  _closed() {
    this._updateUnsaved();
    // Not after leaving the view: the focus would jump to the icon once the view is back
    if (this.isConnected) this._button.focus();
  }
}

// --- Editor ---------------------------------------------------------------------------------------

class FritzThermostatDialEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    else this._render();
  }

  _t(key) {
    return texts(this._hass)[key];
  }

  _changed(values) {
    const config = { ...this._config, ...values };
    // One sensor stays an entity id, several become a list
    const schedule = scheduleList(config.schedule_entity);
    config.schedule_entity = schedule.length > 1 ? schedule : schedule[0];
    for (const key of ["schedule_entity", "name"]) {
      if (!config[key]) delete config[key];
    }
    if (typeof config.entity !== "string") config.entity = "";
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  _data() {
    return { entity: this._config.entity || "", schedule_entity: scheduleList(this._config.schedule_entity), name: this._config.name || "" };
  }

  async _render() {
    if (!this._hass) return;
    if (this._form) {
      this._form.data = this._data();
      return;
    }
    if (this._rendering) return;
    this._rendering = true;
    const defined = customElements.get("ha-form")
      ? true
      : await Promise.race([
          customElements.whenDefined("ha-form").then(() => true),
          new Promise((resolve) => setTimeout(() => resolve(false), 2000)),
        ]);
    this._rendering = false;
    if (defined && !this._forceFallback) {
      const form = document.createElement("ha-form");
      form.hass = this._hass;
      form.schema = [
        { name: "entity", required: true, selector: { entity: { filter: { domain: "climate" }, include_entities: dialClimates(this._hass) } } },
        { name: "schedule_entity", selector: { entity: { multiple: true, filter: { domain: "sensor", integration: DOMAIN } } } },
        { name: "name", selector: { text: {} } },
      ];
      form.data = this._data();
      form.computeLabel = (field) => this._t(field.name);
      form.addEventListener("value-changed", (event) => this._changed(event.detail.value));
      this.shadowRoot.replaceChildren(form);
      this._form = form;
      return;
    }
    this._renderFallback();
  }

  _renderFallback() {
    const hass = this._hass;
    const data = this._data();
    const option = (id, selected) =>
      `<option value="${esc(id)}" ${[].concat(selected).includes(id) ? "selected" : ""}>${esc(id ? hass.states[id]?.attributes?.friendly_name || id : this._t("none"))}</option>`;
    const climates = dialClimates(hass);
    if (data.entity && !climates.includes(data.entity)) climates.unshift(data.entity);
    const sensors = scheduleSensors(hass).map((sensor) => sensor.entityId).sort();
    data.schedule_entity.forEach((id) => sensors.includes(id) || sensors.unshift(id));
    const row = "display:flex;flex-direction:column;gap:4px;margin-bottom:12px";
    this.shadowRoot.innerHTML = `
      <div style="color:var(--primary-text-color)">
        <label style="${row}">${esc(this._t("entity"))}<select name="entity">${["", ...climates].map((id) => option(id, data.entity)).join("")}</select></label>
        <label style="${row}">${esc(this._t("schedule_entity"))}<select name="schedule_entity" multiple size="${Math.min(Math.max(sensors.length, 2), 6)}">${sensors.map((id) => option(id, data.schedule_entity)).join("")}</select></label>
        <label style="${row}">${esc(this._t("name"))}<input name="name" value="${esc(data.name)}"></label>
      </div>`;
    this.shadowRoot.querySelectorAll("select, input").forEach((field) =>
      field.addEventListener("change", () =>
        this._changed({ [field.name]: field.multiple ? [...field.selectedOptions].map((item) => item.value) : field.value }),
      ),
    );
  }
}

// Define the elements once the app is defined, in the registry that is current then (the frontend
// replaces window.customElements with a polyfill for scoped registries, see fritz-thermostat-card.js).
function defineElements() {
  const registry = window.customElements;
  if (!registry.get(CARD_TYPE)) registry.define(CARD_TYPE, FritzThermostatDial);
  if (!registry.get(EDITOR_TYPE)) registry.define(EDITOR_TYPE, FritzThermostatDialEditor);
}

if (window.customElements.get("home-assistant")) {
  defineElements();
} else {
  window.customElements.whenDefined("home-assistant").then(defineElements);
}

const pageLanguage = (document.documentElement.lang || navigator.language || "en").toLowerCase().startsWith("de") ? "de" : "en";
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: pageLanguage === "de" ? "FRITZ!DECT Thermostat (Regler)" : "FRITZ!DECT Thermostat (dial)",
    description:
      pageLanguage === "de"
        ? "Thermostat-Karte mit Symbol zum Wochenplan. Braucht die AVM-Integration FRITZ!SmartHome."
        : "Thermostat card with a button for the weekly schedule. Needs the AVM integration FRITZ!SmartHome.",
    preview: true,
    documentationURL: "https://github.com/tycho991/ha-fritz_thermostat",
  });
}
