// Lovelace card for FRITZ!DECT thermostats, shipped with the integration fritzbox_thermostat_presets.
// Plain ES module without build step or dependencies. It writes only through the actions and
// entities of the integration; all data comes from the states in `hass`.

// model.js with the same ?v= as this module: a cached copy of an older version cannot meet a newer
// card after an update, and both cards share one instance.
const model = await import(new URL(`./model.js${new URL(import.meta.url).search}`, import.meta.url).href);

const CARD_TYPE = "fritz-thermostat-card";
const EDITOR_TYPE = "fritz-thermostat-card-editor";
const DOMAIN = "fritzbox_thermostat_presets";
const ROLES = {
  schedule: "schedule",
  schedule_enabled: "switch",
  holiday_active: "holiday",
  comfort_temperature: "comfort",
  eco_temperature: "eco",
  holiday_temperature: "holidayTemperature",
};
// Error keys of the card's own rule check; translated like the errors of set_schedule
export const RULE_KEYS = ["invalid_window", "not_on_grid", "overlapping_windows", "no_comfort", "too_many_switches"];

const TEXTS = {
  en: {
    name: "FRITZ!DECT Thermostat",
    room: "Room",
    tabSchedule: "Schedule",
    tabHoliday: "Holiday",
    comfort: "Comfort",
    eco: "Eco",
    off: "Off",
    from: "from {time}",
    scheduleActive: "Schedule active",
    holiday: "Holiday",
    noHoliday: "no holiday",
    holidayUntil: "until {time}",
    holidayFrom: "from {time}",
    comfortTemperature: "Comfort",
    ecoTemperature: "Eco",
    holidayTemperature: "Holiday",
    temperatures: "Temperatures",
    holidayTemperatureUnknown: "not known yet",
    unavailable: "Not available",
    scheduleUnavailable: "The schedule of this thermostat is not available.",
    noSchedule: "No schedule known yet. Add comfort blocks and save.",
    addBlock: "Add block on {day}",
    copyDay: "Copy {day}",
    copyTo: "Copy {day} to:",
    workdays: "Weekdays",
    allDays: "All days",
    apply: "Apply",
    cancel: "Cancel",
    block: "{day} {start} to {end}",
    start: "Start",
    end: "End",
    remove: "Delete",
    unsaved: "Unsaved changes",
    alsoFor: "Also save for:",
    linkedFor: "Applies to {rooms}",
    linkedDiffer: "The thermostats differ ({items}). Shown are the values of {room}; a change applies to all.",
    save: "Save",
    discard: "Discard",
    staleHint: "The schedule has been changed on the FRITZ!Box in the meantime.",
    reload: "Discard and load",
    confirmSwitchRoom: "Discard the unsaved changes of {room}?",
    confirmRemoveHoliday: "Remove the holiday {period}?",
    yes: "Yes",
    holidays: "Holiday periods",
    noHolidays: "No holiday planned.",
    onlyIn: "only {rooms}",
    unavailableRooms: "Not available: {rooms}",
    running: "running",
    removeHoliday: "Remove",
    addHoliday: "Plan holiday",
    temperature: "Temperature",
    temperatureOptional: "optional, otherwise {value} °C",
    temperatureUnknown: "optional, otherwise the last known one",
    temperatureRequired: "required: no holiday temperature known yet",
    allRooms: "for all rooms",
    add: "Add",
    absentUntil: "Away now until",
    startAbsence: "Start absence",
    endAbsence: "End absence",
    absenceRunning: "A holiday is running.",
    dateRequired: "Please enter a date.",
    invalidConfig: "{entity} is not a schedule sensor of this integration.",
    noRooms: "No FRITZ!DECT thermostat found. Select schedule sensors of the integration in the card settings.",
    entitiesMissing: "Home Assistant does not provide the device of the sensors; only the schedule is shown.",
    editorEntities: "Thermostats (schedule sensors; empty = all)",
  },
  de: {
    name: "FRITZ!DECT Thermostat",
    room: "Raum",
    tabSchedule: "Wochenplan",
    tabHoliday: "Urlaub",
    comfort: "Komfort",
    eco: "Absenkung",
    off: "Aus",
    from: "ab {time}",
    scheduleActive: "Zeitplan aktiv",
    holiday: "Urlaub",
    noHoliday: "kein Urlaub",
    holidayUntil: "bis {time}",
    holidayFrom: "ab {time}",
    comfortTemperature: "Komfort",
    ecoTemperature: "Eco",
    holidayTemperature: "Urlaub",
    temperatures: "Temperaturen",
    holidayTemperatureUnknown: "noch nicht bekannt",
    unavailable: "Nicht verfügbar",
    scheduleUnavailable: "Der Zeitplan dieses Thermostats ist nicht verfügbar.",
    noSchedule: "Noch kein Plan bekannt. Komfort-Blöcke anlegen und speichern.",
    addBlock: "Block am {day} anlegen",
    copyDay: "{day} kopieren",
    copyTo: "{day} kopieren nach:",
    workdays: "Werktage",
    allDays: "Alle Tage",
    apply: "Übernehmen",
    cancel: "Abbrechen",
    block: "{day} {start} bis {end}",
    start: "Beginn",
    end: "Ende",
    remove: "Löschen",
    unsaved: "Ungespeicherte Änderungen",
    alsoFor: "Auch speichern für:",
    linkedFor: "Gilt für {rooms}",
    linkedDiffer: "Die Regler sind unterschiedlich eingestellt ({items}). Angezeigt sind die Werte von {room}; eine Änderung gilt für alle.",
    save: "Speichern",
    discard: "Verwerfen",
    staleHint: "Der Plan wurde inzwischen auf der Fritzbox geändert.",
    reload: "Verwerfen und neu laden",
    confirmSwitchRoom: "Ungespeicherte Änderungen von {room} verwerfen?",
    confirmRemoveHoliday: "Urlaub {period} entfernen?",
    yes: "Ja",
    holidays: "Urlaubszeiträume",
    noHolidays: "Kein Urlaub geplant.",
    onlyIn: "nur {rooms}",
    unavailableRooms: "Nicht verfügbar: {rooms}",
    running: "läuft",
    removeHoliday: "Entfernen",
    addHoliday: "Urlaub planen",
    temperature: "Temperatur",
    temperatureOptional: "optional, sonst {value} °C",
    temperatureUnknown: "optional, sonst die zuletzt bekannte",
    temperatureRequired: "Pflicht: noch keine Urlaubstemperatur bekannt",
    allRooms: "für alle Räume",
    add: "Hinzufügen",
    absentUntil: "Jetzt abwesend bis",
    startAbsence: "Abwesenheit starten",
    endAbsence: "Abwesenheit beenden",
    absenceRunning: "Ein Urlaub läuft gerade.",
    dateRequired: "Bitte ein Datum eingeben.",
    invalidConfig: "{entity} ist kein Zeitplan-Sensor dieser Integration.",
    noRooms: "Kein FRITZ!DECT-Thermostat gefunden. In den Karteneinstellungen Zeitplan-Sensoren der Integration auswählen.",
    entitiesMissing: "Home Assistant liefert das Gerät der Sensoren nicht; es wird nur der Zeitplan gezeigt.",
    editorEntities: "Thermostate (Zeitplan-Sensoren; leer = alle)",
  },
};

const ICONS = {
  plus: "M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",
  copy: "M19,21H8V7H19M19,5H8A2,2 0 0,0 6,7V21A2,2 0 0,0 8,23H19A2,2 0 0,0 21,21V7A2,2 0 0,0 19,5M16,1H4A2,2 0 0,0 2,3V17H4V3H16V1Z",
  delete: "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z",
};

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

const exceptionCache = new Map();

/** Exception texts of the integration in a language (frontend/get_translations). */
function loadExceptions(hass, language) {
  if (!exceptionCache.has(language)) {
    const request = hass
      .callWS({ type: "frontend/get_translations", language, category: "exceptions", integration: [DOMAIN] })
      .then((result) => result?.resources || {})
      .catch(() => {
        exceptionCache.delete(language); // ask again later
        return null;
      });
    exceptionCache.set(language, request);
  }
  return exceptionCache.get(language);
}

const STYLE = `
  :host { display: block; }
  .card {
    background: var(--ha-card-background, var(--card-background-color, #fff));
    color: var(--primary-text-color, #212121);
    border-radius: var(--ha-card-border-radius, 12px);
    border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    box-shadow: var(--ha-card-box-shadow, none);
    padding: 16px;
    box-sizing: border-box;
    font-size: 14px;
    --fritz-comfort: var(--fritz-comfort-color, var(--state-climate-heat-color, #ff8100));
    --fritz-accent: var(--primary-color, #03a9f4);
    --fritz-divider: var(--divider-color, rgba(127, 127, 127, 0.3));
    --fritz-muted: var(--secondary-text-color, #727272);
    --fritz-error: var(--error-color, #db4437);
    --fritz-warning: var(--warning-color, #ffa600);
  }
  * { box-sizing: border-box; }
  .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
  .title { font-size: 1.15em; font-weight: 500; margin: 0; }
  .linked { margin: 2px 0 0; font-size: 0.9em; color: var(--secondary-text-color); }
  select, input, button { font: inherit; color: inherit; }
  select, input {
    background: var(--input-fill-color, transparent);
    color: var(--primary-text-color);
    border: 1px solid var(--fritz-divider);
    border-radius: 6px;
    padding: 6px 8px;
    min-height: 36px;
    max-width: 100%;
  }
  select option { background: var(--card-background-color, #fff); color: var(--primary-text-color); }
  input[type="number"] { width: 5.5em; }
  .status { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 12px 0 4px; }
  .phase { margin-right: auto; color: var(--fritz-muted); }
  .phase strong { color: var(--primary-text-color); font-weight: 500; }
  .chip {
    display: inline-flex; align-items: center; gap: 6px;
    border: 1px solid var(--fritz-divider); border-radius: 16px;
    padding: 4px 12px; min-height: 32px; background: transparent; cursor: pointer;
  }
  .chip[aria-pressed="true"], .chip.on {
    background: color-mix(in srgb, var(--fritz-accent) 18%, transparent);
    border-color: var(--fritz-accent);
  }
  .chip.holiday.on {
    background: color-mix(in srgb, var(--fritz-comfort) 22%, transparent);
    border-color: var(--fritz-comfort);
  }
  .chip:disabled { cursor: default; opacity: 0.6; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--fritz-muted); }
  .chip[aria-pressed="true"] .dot { background: var(--fritz-accent); }
  .chip.holiday.on .dot { background: var(--fritz-comfort); }
  .temps { display: flex; flex-wrap: wrap; gap: 12px; margin: 12px 0; }
  .temps label { display: flex; flex-direction: column; gap: 2px; font-size: 0.85em; color: var(--fritz-muted); }
  .temps .field { display: flex; align-items: center; gap: 4px; color: var(--primary-text-color); font-size: 1rem; }
  .tabs { display: flex; border-bottom: 1px solid var(--fritz-divider); margin: 8px 0 12px; }
  .tab {
    background: none; border: none; border-bottom: 2px solid transparent;
    padding: 8px 16px; cursor: pointer; color: var(--fritz-muted);
  }
  .tab[aria-selected="true"] { color: var(--fritz-accent); border-bottom-color: var(--fritz-accent); }
  .grid { display: grid; grid-template-columns: 2.2em 1fr auto; gap: 4px 6px; align-items: center; }
  .axis { position: relative; height: 1.2em; font-size: 0.75em; color: var(--fritz-muted); }
  .axis span { position: absolute; transform: translateX(-50%); }
  .axis span:first-of-type { transform: none; }
  .axis span:last-of-type { transform: translateX(-100%); }
  .axis span.hide { visibility: hidden; }
  .day { font-size: 0.9em; color: var(--fritz-muted); position: relative; z-index: 1; }
  .day.today { color: var(--fritz-accent); font-weight: 700; }
  .today-band {
    grid-column: 1 / -1; align-self: stretch; margin: -2px -6px; border-radius: 8px; pointer-events: none;
    background: color-mix(in srgb, var(--fritz-accent) 14%, transparent);
    box-shadow: inset 3px 0 0 var(--fritz-accent);
  }
  .day.invalid { color: var(--fritz-error); font-weight: 600; }
  .track {
    position: relative; z-index: 1; height: 34px; border-radius: 6px;
    background-color: color-mix(in srgb, var(--fritz-divider) 35%, transparent);
    background-image: repeating-linear-gradient(to right, var(--fritz-divider) 0 1px, transparent 1px calc(100% / 8));
    touch-action: pan-y;
  }
  .track.invalid { outline: 2px solid var(--fritz-error); }
  .block {
    position: absolute; top: 3px; bottom: 3px; border-radius: 5px;
    background: var(--fritz-comfort); color: rgba(0, 0, 0, 0.87);
    font-size: 0.72em; line-height: 28px; overflow: hidden; white-space: nowrap; text-align: center;
    cursor: grab; touch-action: none; user-select: none; -webkit-user-select: none;
    min-width: 6px;
  }
  .grid.readonly .block { cursor: default; }
  .block:focus-visible { outline: 2px solid var(--primary-text-color); outline-offset: 1px; }
  .block.selected { box-shadow: 0 0 0 2px var(--card-background-color, #fff), 0 0 0 4px var(--primary-text-color); }
  .block.dragging { opacity: 0.85; cursor: grabbing; }
  .handle { position: absolute; top: 0; bottom: 0; width: 10px; cursor: ew-resize; }
  .handle.start { left: 0; }
  .handle.end { right: 0; }
  @media (pointer: coarse) { .handle { width: 14px; } }
  .rowtools { display: flex; gap: 2px; position: relative; z-index: 1; }
  .now {
    position: absolute; top: 0; bottom: 0; left: var(--now, -10px); width: 2px; margin-left: -1px; z-index: 2;
    background: var(--fritz-accent); opacity: 0.45; pointer-events: none;
  }
  .track.today .now { opacity: 1; box-shadow: 0 0 0 1px var(--card-background-color, #fff); border-radius: 1px; }
  .track.today .now::after {
    content: ""; position: absolute; left: 50%; top: -3px; width: 8px; height: 8px; margin-left: -4px; border-radius: 50%;
    background: var(--fritz-accent); box-shadow: 0 0 0 2px var(--card-background-color, #fff);
  }
  .nowchip {
    position: absolute; top: 0; left: clamp(1.8em, var(--now, -100px), calc(100% - 1.8em)); transform: translateX(-50%);
    padding: 0 5px; border-radius: 8px; line-height: 1.2em; white-space: nowrap; pointer-events: none;
    background: var(--fritz-accent); color: var(--text-primary-color, #fff); font-weight: 500; font-variant-numeric: tabular-nums;
  }
  .nowchip:empty { display: none; }
  @media (prefers-reduced-motion: no-preference) { .now, .nowchip { transition: left 0.4s ease; } }
  .icon {
    display: inline-flex; align-items: center; justify-content: center;
    width: 32px; height: 32px; padding: 0; border-radius: 50%;
    border: none; background: transparent; cursor: pointer; color: var(--fritz-muted);
  }
  .icon:hover:not(:disabled) { background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
  .icon:disabled { opacity: 0.35; cursor: default; }
  .icon svg { width: 20px; height: 20px; fill: currentColor; }
  .panel {
    margin-top: 10px; padding: 10px; border-radius: 8px;
    border: 1px solid var(--fritz-divider); display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
  }
  .panel .grow { flex: 1 1 100%; }
  .checks { display: flex; flex-wrap: wrap; gap: 4px 12px; }
  .checks label { display: inline-flex; align-items: center; gap: 4px; min-height: 32px; }
  button.action {
    border: 1px solid var(--fritz-divider); background: transparent; border-radius: 18px;
    padding: 6px 16px; min-height: 36px; cursor: pointer;
  }
  button.primary { background: var(--fritz-accent); border-color: var(--fritz-accent); color: var(--text-primary-color, #fff); }
  button.action:disabled { opacity: 0.5; cursor: default; }
  .message { margin-top: 10px; padding: 8px 10px; border-radius: 6px; border-left: 4px solid; }
  .message.error { border-color: var(--fritz-error); background: color-mix(in srgb, var(--fritz-error) 12%, transparent); }
  .message.warning { border-color: var(--fritz-warning); background: color-mix(in srgb, var(--fritz-warning) 14%, transparent); }
  .message.info { border-color: var(--fritz-divider); color: var(--fritz-muted); }
  .message .buttons { display: flex; gap: 8px; margin-top: 8px; flex-wrap: wrap; }
  .notice { color: var(--fritz-muted); margin: 8px 0; }
  .unavailable { color: var(--fritz-muted); text-align: center; padding: 24px 0; }
  ul.periods { list-style: none; padding: 0; margin: 0 0 12px; }
  ul.periods li {
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    padding: 8px 0; border-bottom: 1px solid var(--fritz-divider);
  }
  ul.periods li .when { margin-right: auto; }
  ul.periods li .rooms { flex-basis: 100%; font-size: 0.85em; color: var(--fritz-muted); }
  .badge {
    font-size: 0.75em; padding: 2px 8px; border-radius: 10px;
    background: color-mix(in srgb, var(--fritz-comfort) 25%, transparent);
  }
  h3 { font-size: 1em; font-weight: 500; margin: 16px 0 8px; }
  form { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: flex-end; }
  form label { display: flex; flex-direction: column; gap: 2px; font-size: 0.85em; color: var(--fritz-muted); }
  label.inline { display: flex; flex-direction: row; align-items: center; gap: 4px; min-height: 36px; font-size: 1em; color: inherit; }
  .when-fields { display: flex; gap: 4px; }
  .hint { font-size: 0.8em; color: var(--fritz-muted); flex-basis: 100%; }
  .hint.required { color: var(--fritz-error); }
  :host([narrow]) .card { padding: 12px; }
  :host([narrow]) .grid { grid-template-columns: 1.8em 1fr auto; gap: 4px; }
  :host([narrow]) .tab { padding: 8px 10px; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
`;

class FritzThermostatCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = { entities: [] };
    this._rooms = [];
    this._invalid = [];
    this._roomId = null;
    this._tab = "schedule";
    this._drafts = new Map(); // room id -> {days, base}
    this._awaitingSave = new Map(); // room id -> {before, saved}: plans (blocks) of the sensor before saving and sent
    this._selected = null; // {day, index}
    this._copy = null; // {from, targets: Set}
    this._saveTargets = new Set();
    this._confirm = null; // {text, run}
    this._error = null;
    this._busy = false;
    this._holidayForm = null;
    this._absence = null;
    this._exceptions = {};
    this._language = "en";
    this._sections = {};
    this._drag = null;
    this._refs = null;
    this._narrow = false;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><div class="card"></div>`;
    this._root = this.shadowRoot.querySelector(".card");
    this.shadowRoot.addEventListener("click", (event) => this._onClick(event));
    this.shadowRoot.addEventListener("change", (event) => this._onChange(event));
    this.shadowRoot.addEventListener("input", (event) => this._onInput(event));
    this.shadowRoot.addEventListener("dblclick", (event) => this._onDblClick(event));
    this.shadowRoot.addEventListener("pointerdown", (event) => this._onPointerDown(event));
    this.shadowRoot.addEventListener("keydown", (event) => this._onKeyDown(event));
    this.shadowRoot.addEventListener("submit", (event) => event.preventDefault());
  }

  static getConfigElement() {
    return document.createElement(EDITOR_TYPE);
  }

  static getStubConfig() {
    return { entities: [] };
  }

  setConfig(config) {
    if (!config || typeof config !== "object") throw new Error("Invalid configuration");
    if (config.entities !== undefined && !Array.isArray(config.entities)) {
      throw new Error("entities must be a list of schedule sensors");
    }
    if (config.linked !== undefined && typeof config.linked !== "boolean") throw new Error("linked must be true or false");
    if (config.title !== undefined && typeof config.title !== "string") throw new Error("title must be a text");
    this._config = { ...config, entities: (config.entities || []).map((entry) => (typeof entry === "string" ? entry : entry?.entity)) };
    this._refs = null;
    if (this._hass) this._update();
  }

  set hass(hass) {
    this._hass = hass;
    const language = languageOf(hass);
    const retry = this._exceptionsRetryAt && Date.now() >= this._exceptionsRetryAt;
    if (language !== this._language || !this._exceptionsLoaded || retry) {
      this._exceptionsRetryAt = null;
      this._language = language;
      this._exceptionsLoaded = true;
      loadExceptions(hass, language).then((resources) => {
        if (!resources) {
          this._exceptionsRetryAt = Date.now() + 10000; // not with every state change
          return;
        }
        this._exceptions = resources;
        this._sections = {};
        this._render();
      });
    }
    this._update();
  }

  get hass() {
    return this._hass;
  }

  /** True while a room has an unsaved draft of its plan (read by the dial card's dialog). */
  get hasUnsavedChanges() {
    return this._drafts.size > 0;
  }

  getCardSize() {
    return 9;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  connectedCallback() {
    if (this._hass && this._config && this._refs === null) this._update();
    if (!this._resizeObserver && "ResizeObserver" in window) {
      this._resizeObserver = new ResizeObserver((entries) => {
        const width = entries[0].contentRect.width;
        // Width of a day track: card minus padding, weekday column and the two buttons
        this._trackWidth = Math.max(width - 140, 100);
        const narrow = width < 460;
        if (narrow !== this._narrow) {
          this._narrow = narrow;
          this.toggleAttribute("narrow", narrow);
          this._sections = {};
          this._render();
        } else {
          this._placeNow(); // the hidden axis numbers depend on the width
        }
      });
    }
    this._resizeObserver?.observe(this);
    if (!this._onVisible) {
      this._onVisible = () => {
        if (document.visibilityState !== "visible") return;
        this._placeNow();
        this._scheduleTick();
      };
    }
    document.addEventListener("visibilitychange", this._onVisible);
    this._placeNow();
    this._scheduleTick();
  }

  disconnectedCallback() {
    this._resizeObserver?.disconnect();
    clearTimeout(this._tickTimer);
    this._tickTimer = null;
    document.removeEventListener("visibilitychange", this._onVisible);
    if (this._drag) {
      // No pointerup will arrive; draw everything anew once the card is back
      this._drag = null;
      this._sections = {};
      this._refs = null;
    }
  }

  // --- Data -----------------------------------------------------------------------------------

  _t(key, values) {
    return fill((TEXTS[this._language] || TEXTS.en)[key] ?? TEXTS.en[key] ?? key, values);
  }

  get _timeZone() {
    return this._hass?.config?.time_zone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  }

  _resolveRooms() {
    const hass = this._hass;
    const registry = hass.entities || {};
    const values = Object.values(registry);
    const hasRegistry = values.some((entry) => entry && "platform" in entry);
    const isSchedule = (id) => {
      const entry = registry[id];
      if (hasRegistry) return !!entry && entry.platform === DOMAIN && entry.translation_key === "schedule" && id in hass.states;
      const state = hass.states[id];
      return id.startsWith("sensor.") && !!state && "schedule" in (state.attributes || {});
    };

    let ids = this._config.entities.filter(Boolean);
    const invalid = [];
    if (!ids.length) {
      ids = hasRegistry
        ? values.filter((entry) => entry.platform === DOMAIN && entry.translation_key === "schedule").map((entry) => entry.entity_id)
        : Object.keys(hass.states).filter(isSchedule);
    } else {
      ids.forEach((id) => {
        if (!isSchedule(id)) invalid.push(id);
      });
      ids = ids.filter(isSchedule);
    }

    const rooms = ids.map((id) => {
      const entry = registry[id];
      const device = entry?.device_id ? hass.devices?.[entry.device_id] : null;
      const entities = { schedule: id };
      if (hasRegistry && entry?.device_id) {
        for (const other of values) {
          if (other.device_id === entry.device_id && other.platform === DOMAIN && ROLES[other.translation_key]) {
            entities[ROLES[other.translation_key]] = other.entity_id;
          }
        }
      }
      // Names from the FRITZ!Box may start with a space
      const name = String(device?.name_by_user || device?.name || hass.states[id]?.attributes?.friendly_name || id).trim();
      return { id, name, entities };
    });
    if (!this._config.entities.filter(Boolean).length) rooms.sort((a, b) => a.name.localeCompare(b.name));
    this._hasRegistry = hasRegistry;
    return { rooms, invalid };
  }

  _update() {
    if (!this._hass) return;
    const { rooms, invalid } = this._resolveRooms();
    this._rooms = rooms;
    this._invalid = invalid;
    if (!rooms.some((room) => room.id === this._roomId)) {
      this._roomId = rooms[0]?.id ?? null;
      this._selected = null;
      this._copy = null;
    }
    const room = this._room;
    // Only redraw when something of the shown room changed
    // Linked rooms: the other rooms count too (hint on differences)
    const shown = this._linked ? rooms : [room];
    const refs = room
      ? [rooms.map((r) => r.id + r.name).join(), this._language, ...shown.flatMap((r) => Object.values(r.entities).map((id) => this._hass.states[id]))]
      : [rooms.length, invalid.join(), this._language];
    if (this._refs && refs.length === this._refs.length && refs.every((ref, index) => ref === this._refs[index])) return;
    this._refs = refs;
    this._syncDrafts();
    if (!this._drag) this._render();
  }

  get _room() {
    return this._rooms.find((room) => room.id === this._roomId) || null;
  }

  /** `linked: true` with several rooms: one plan and one set of values, written to all rooms. */
  get _linked() {
    return this._config.linked === true && this._rooms.length > 1;
  }

  /** Entities of one role in all rooms when linked, else only in the shown room. */
  _targets(role) {
    const rooms = this._linked ? this._rooms : [this._room];
    return rooms.map((room) => room?.entities[role]).filter(Boolean);
  }

  /** Labels of the values in which the linked rooms differ from the shown room. */
  _linkedDifferences() {
    if (!this._linked) return [];
    // A room that cannot be read has no value to differ in
    const value = (room, role) => {
      const state = this._state(role, room)?.state;
      return state === "unavailable" ? undefined : state;
    };
    const checks = [
      ["tabSchedule", (room) => (value(room, "schedule") === undefined ? undefined : JSON.stringify(this._currentSchedule(room)))],
      ["scheduleActive", (room) => value(room, "switch")],
      ["comfortTemperature", (room) => value(room, "comfort")],
      ["ecoTemperature", (room) => value(room, "eco")],
      ["holidayTemperature", (room) => value(room, "holidayTemperature")],
    ];
    return checks
      .filter(([, read]) => new Set(this._rooms.map(read).filter((item) => item !== undefined)).size > 1)
      .map(([label]) => this._t(label));
  }

  _state(role, room = this._room) {
    const id = room?.entities[role];
    return id ? this._hass.states[id] : undefined;
  }

  _currentSchedule(room = this._room) {
    return this._state("schedule", room)?.attributes?.schedule || null;
  }

  _syncDrafts() {
    for (const room of this._rooms) {
      const waiting = this._awaitingSave.get(room.id);
      if (waiting) {
        const schedule = this._currentSchedule(room);
        const draft = this._drafts.get(room.id);
        const verdict = model.afterSave({
          ...waiting,
          current: schedule ? model.fromSchedule(schedule) : null,
          draft: draft?.days ?? null,
        });
        if (verdict !== "wait") {
          // The saved plan has arrived: forget the save; edits made since then stay on the new base
          this._awaitingSave.delete(room.id);
          if (verdict === "drop") this._drafts.delete(room.id);
          else draft.base = JSON.stringify(schedule);
        }
      }
      const draft = this._drafts.get(room.id);
      if (draft && model.sameDays(draft.days, model.fromSchedule(this._currentSchedule(room)))) {
        this._drafts.delete(room.id);
      }
    }
  }

  _draft(create = false) {
    const room = this._room;
    if (!room) return null;
    let draft = this._drafts.get(room.id);
    if (!draft && create) {
      const current = this._currentSchedule(room);
      draft = { days: model.fromSchedule(current), base: JSON.stringify(current) };
      this._drafts.set(room.id, draft);
    }
    return draft || null;
  }

  _days() {
    return this._draft()?.days || model.fromSchedule(this._currentSchedule());
  }

  _editable() {
    const sensor = this._state("schedule");
    return !!sensor && sensor.state !== "unavailable" && !this._busy;
  }

  // --- Formatting -------------------------------------------------------------------------------

  _weekday(index, style = "long") {
    // 1 January 2024 was a Monday
    return new Intl.DateTimeFormat(this._hass?.locale?.language || this._language, { weekday: style, timeZone: "UTC" }).format(
      new Date(Date.UTC(2024, 0, 1 + index)),
    );
  }

  _formatMoment(ms, { year = false, weekday = false } = {}) {
    const options = { timeZone: this._timeZone, day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" };
    if (year) options.year = "numeric";
    if (weekday) options.weekday = "short";
    return new Intl.DateTimeFormat(this._hass?.locale?.language || this._language, options).format(new Date(ms));
  }

  _formatTime(ms) {
    return new Intl.DateTimeFormat(this._hass?.locale?.language || this._language, {
      timeZone: this._timeZone,
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).format(new Date(ms));
  }

  /** A temperature with the decimal sign of the user's language, like the number fields show it. */
  _formatTemperature(value) {
    return new Intl.NumberFormat(this._hass?.locale?.language || this._language, { minimumFractionDigits: 1 }).format(Number(value));
  }

  _errorText(key, placeholders = {}) {
    const text = this._exceptions[`component.${DOMAIN}.exceptions.${key}.message`];
    return text ? fill(text, placeholders) : `${key} ${Object.values(placeholders).filter(Boolean).join(" ")}`.trim();
  }

  _ruleError(days) {
    const error = model.validate(days);
    if (!error) return null;
    const index = model.WEEKDAYS.indexOf(error.day);
    return {
      ...error,
      index,
      text: this._errorText(error.key, { day: index >= 0 ? this._weekday(index) : "", window: error.window || "" }),
    };
  }

  _serviceError(err) {
    const source = err?.translation_key ? err : err?.error?.translation_key ? err.error : null;
    if (source && source.translation_domain === DOMAIN) {
      const text = this._exceptions[`component.${DOMAIN}.exceptions.${source.translation_key}.message`];
      if (text) return fill(text, source.translation_placeholders || {});
    }
    return err?.message || err?.error?.message || String(err);
  }

  // --- Rendering ------------------------------------------------------------------------------

  _render() {
    if (!this._hass) return;
    if (this.hasUnsavedChanges !== !!this._unsavedReported) {
      this._unsavedReported = this.hasUnsavedChanges;
      this.dispatchEvent(new CustomEvent("fritz-unsaved-changed")); // for the dial card
    }
    const parts = {};
    const room = this._room;
    parts.header = this._renderHeader();
    if (!room) {
      parts.body = `<div class="message info">${esc(this._t("noRooms"))}</div>`;
    } else {
      parts.status = this._renderStatus();
      parts.temps = this._renderTemperatures();
      parts.tabs = this._renderTabs();
      parts.body = this._tab === "holiday" ? this._renderHoliday() : this._renderSchedule();
    }
    parts.messages = this._renderMessages();

    const order = ["header", "status", "temps", "tabs", "body", "messages"];
    for (const name of order) {
      let element = this._root.querySelector(`:scope > [data-section="${name}"]`);
      const html = parts[name];
      if (html === undefined) {
        element?.remove();
        delete this._sections[name];
        continue;
      }
      if (!element) {
        element = document.createElement("div");
        element.dataset.section = name;
        const next = order.slice(order.indexOf(name) + 1).map((n) => this._root.querySelector(`:scope > [data-section="${n}"]`)).find(Boolean);
        this._root.insertBefore(element, next || null);
      }
      if (this._sections[name] !== html) {
        element.innerHTML = html;
        this._sections[name] = html;
      }
    }
    if (this._drag && !this._drag.element.isConnected) this._drag = null;
    this._placeNow();
  }

  /** Moves the marker of the current time without touching the HTML of the grid. A new weekday
   * needs a new grid: then render, but never while a block is dragged (the render on release
   * takes the new day). */
  _placeNow() {
    const grid = this._root.querySelector(".grid");
    if (!grid || !this._hass) return;
    const { day, minute } = model.weekdayMinute(Date.now(), this._timeZone);
    if (day !== this._renderedDay) {
      if (!this._drag) this._render();
      return;
    }
    grid.style.setProperty("--now", `${(minute / model.MINUTES_PER_DAY) * 100}%`);
    const chip = grid.querySelector(".nowchip");
    if (chip) chip.textContent = model.formatTime(minute);
    // Hide axis numbers the time label would cover
    const width = this._trackWidth || 300;
    for (const label of grid.querySelectorAll(".axis span[data-hour]")) {
      const distance = (Math.abs(Number(label.dataset.hour) * 60 - minute) / model.MINUTES_PER_DAY) * width;
      label.classList.toggle("hide", distance < 28);
    }
  }

  /** Next tick at the next full minute; each tick reads the clock again, so a late one (tab in
   * the background, phone asleep) jumps to the right time. */
  _scheduleTick() {
    clearTimeout(this._tickTimer);
    this._tickTimer = setTimeout(() => {
      // Nothing to do while the card is not shown (e.g. in the closed dialog of the dial card,
      // which keeps it); showing it again renders, and the render places the marker.
      if (this.getClientRects().length) this._placeNow();
      this._scheduleTick();
    }, 60000 - (Date.now() % 60000) + 50);
  }

  _renderHeader() {
    const invalid = this._invalid
      .map((entity) => `<div class="message warning">${esc(this._t("invalidConfig", { entity }))}</div>`)
      .join("");
    const missing = this._room && !this._hasRegistry ? `<div class="message info">${esc(this._t("entitiesMissing"))}</div>` : "";
    let title = `<h2 class="title">${esc(this._config.title || this._t("name"))}</h2>`;
    if (this._rooms.length === 1) title = `<h2 class="title">${esc(this._config.title || this._rooms[0].name)}</h2>`;
    if (this._linked) {
      const names = this._rooms.map((room) => room.name);
      const differences = this._linkedDifferences();
      const differ = differences.length
        ? `<div class="message warning">${esc(this._t("linkedDiffer", { items: differences.join(", "), room: this._room.name }))}</div>`
        : "";
      title = `<h2 class="title">${esc(this._config.title || names.join(" + "))}</h2>`;
      return `<div class="header">${title}</div><p class="linked">${esc(this._t("linkedFor", { rooms: names.join(", ") }))}</p>${differ}${invalid}${missing}`;
    }
    if (this._rooms.length > 1) {
      const options = this._rooms
        .map((room) => `<option value="${esc(room.id)}" ${room.id === this._roomId ? "selected" : ""}>${esc(room.name)}</option>`)
        .join("");
      title = `<select data-action="room" aria-label="${esc(this._t("room"))}">${options}</select>`;
    }
    return `<div class="header">${title}</div>${invalid}${missing}`;
  }

  _renderStatus() {
    const sensor = this._state("schedule");
    const sw = this._state("switch");
    let phase = esc(this._t("unavailable"));
    if (sensor && sensor.state in { comfort: 1, eco: 1, off: 1 }) {
      phase = `<strong>${esc(this._t(sensor.state))}</strong>`;
      const next = Date.parse(sensor.attributes.next_change);
      if (Number.isFinite(next) && sensor.attributes.next_phase) {
        const sameDay = model.dateKey(next, this._timeZone) === model.dateKey(Date.now(), this._timeZone);
        const time = sameDay ? this._formatTime(next) : `${this._weekday(this._weekdayIndex(next), "short")} ${this._formatTime(next)}`;
        phase += ` · ${esc(this._t("from", { time }))} ${esc(this._t(sensor.attributes.next_phase))}`;
      }
    }

    let chips = "";
    if (sw) {
      const on = sw.state === "on";
      const disabled = sw.state === "unavailable" || this._busy;
      chips += `<button class="chip" data-action="toggle-schedule" aria-pressed="${on}" ${disabled ? "disabled" : ""}><span class="dot"></span>${esc(this._t("scheduleActive"))}</button>`;
    }
    const holidays = this._holidays();
    if (holidays.count) {
      const now = Date.now();
      // With several rooms the holiday is over when the last one ends
      const ends = holidays.on ? model.runningPeriods(holidays.periods, now).map((period) => period.end) : [];
      const next = model.nextPeriod(holidays.periods, now);
      let text = this._t(holidays.unknown.length ? "unavailable" : "noHoliday");
      if (holidays.on) text = ends.length ? this._t("holidayUntil", { time: this._formatMoment(Math.max(...ends)) }) : this._t("running");
      else if (next && !holidays.unknown.length) text = this._t("holidayFrom", { time: this._formatMoment(next.start) });
      chips += `<button class="chip holiday ${holidays.on ? "on" : ""}" data-action="tab" data-tab="holiday"><span class="dot"></span>${esc(this._t("holiday"))}: ${esc(text)}</button>`;
    }
    return `<div class="status"><span class="phase">${phase}</span>${chips}</div>`;
  }

  _weekdayIndex(ms) {
    const [year, month, day] = model.dateKey(ms, this._timeZone).split("-").map(Number);
    return (new Date(Date.UTC(year, month - 1, day)).getUTCDay() + 6) % 7;
  }

  _renderTemperatures() {
    const fields = [
      ["comfort", "comfortTemperature"],
      ["eco", "ecoTemperature"],
      ["holidayTemperature", "holidayTemperature"],
    ]
      .map(([role, label]) => {
        const state = this._state(role);
        if (!state) return "";
        const unavailable = state.state === "unavailable";
        const known = !["unknown", "unavailable", ""].includes(state.state);
        const attrs = state.attributes || {};
        const placeholder = role === "holidayTemperature" && !known ? this._t("holidayTemperatureUnknown") : "";
        return `<label>${esc(this._t(label))}<span class="field"><input type="number" inputmode="decimal" data-action="temperature" data-role="${esc(role)}"
          min="${esc(attrs.min ?? 8)}" max="${esc(attrs.max ?? 28)}" step="${esc(attrs.step ?? 0.5)}"
          value="${known ? esc(state.state) : ""}" placeholder="${esc(placeholder)}" ${unavailable || this._busy ? "disabled" : ""}
          aria-label="${esc(`${this._t("temperatures")}: ${this._t(label)}`)}" style="${placeholder ? "width: 11.5em" : ""}">°C</span></label>`;
      })
      .join("");
    return fields ? `<div class="temps">${fields}</div>` : undefined;
  }

  _renderTabs() {
    const tab = (id, label) =>
      `<button class="tab" role="tab" data-action="tab" data-tab="${id}" aria-selected="${this._tab === id}">${esc(this._t(label))}</button>`;
    return `<div class="tabs" role="tablist">${tab("schedule", "tabSchedule")}${this._holidays().count ? tab("holiday", "tabHoliday") : ""}</div>`;
  }

  _renderSchedule() {
    const sensor = this._state("schedule");
    if (!sensor || sensor.state === "unavailable") {
      return `<div class="unavailable">${esc(this._t("scheduleUnavailable"))}</div>`;
    }
    const draft = this._draft();
    const days = this._days();
    const editable = this._editable();
    const error = draft ? this._ruleError(days) : null;
    const hours = this._narrow ? [0, 6, 12, 18, 24] : [0, 3, 6, 9, 12, 15, 18, 21, 24];
    const axis = hours.map((hour) => `<span style="left:${(hour / 24) * 100}%" data-hour="${hour}">${hour}</span>`).join("");
    // Today is part of the HTML (changes once a day), the minute is not: _placeNow() sets it
    // afterwards, so the minute tick never replaces the grid (focus, selection, dragging).
    const today = model.weekdayMinute(Date.now(), this._timeZone).day;
    this._renderedDay = today;

    // Fixed rows (axis = 1): the band of today must not shift the automatic placement
    let rows = `<span style="grid-row:1"></span><div class="axis" style="grid-row:1" aria-hidden="true">${axis}<div class="nowchip"></div></div><span style="grid-row:1"></span>`;
    days.forEach((blocks, dayIndex) => {
      const dayName = this._weekday(dayIndex);
      const invalid = error && error.index === dayIndex;
      const isToday = dayIndex === today;
      const row = dayIndex + 2;
      const blockHtml = blocks
        .map((block, index) => {
          const [start, end] = block;
          const label = this._t("block", { day: dayName, start: model.formatTime(start), end: model.formatTime(end) });
          const selected = this._selected && this._selected.day === dayIndex && this._selected.index === index;
          const handles = editable ? `<span class="handle start" data-part="start"></span><span class="handle end" data-part="end"></span>` : "";
          return `<div class="block ${selected ? "selected" : ""}" role="button" tabindex="0" data-day="${dayIndex}" data-index="${index}"
            style="left:${(start / model.MINUTES_PER_DAY) * 100}%;width:${((end - start) / model.MINUTES_PER_DAY) * 100}%"
            aria-label="${esc(label)}" title="${esc(label)}">${handles}${this._labelFits(start, end) ? `<span class="label">${model.formatTime(start)}–${model.formatTime(end)}</span>` : ""}</div>`;
        })
        .join("");
      const canAdd = editable && model.freeBlock(blocks);
      if (isToday) rows += `<div class="today-band" style="grid-row:${row}" aria-hidden="true"></div>`;
      rows += `<span class="day ${invalid ? "invalid" : ""} ${isToday ? "today" : ""}" style="grid-row:${row};grid-column:1" title="${esc(dayName)}">${esc(this._weekday(dayIndex, "short"))}</span>
        <div class="track ${invalid ? "invalid" : ""} ${isToday ? "today" : ""}" style="grid-row:${row};grid-column:2" data-day="${dayIndex}" aria-label="${esc(dayName)}" ${isToday ? 'aria-current="date"' : ""}>${blockHtml}<span class="now" aria-hidden="true"></span></div>
        <span class="rowtools" style="grid-row:${row};grid-column:3">
          <button class="icon" data-action="add" data-day="${dayIndex}" title="${esc(this._t("addBlock", { day: dayName }))}" aria-label="${esc(this._t("addBlock", { day: dayName }))}" ${canAdd ? "" : "disabled"}>${icon(ICONS.plus)}</button>
          <button class="icon" data-action="copy" data-day="${dayIndex}" title="${esc(this._t("copyDay", { day: dayName }))}" aria-label="${esc(this._t("copyDay", { day: dayName }))}" ${editable ? "" : "disabled"}>${icon(ICONS.copy)}</button>
        </span>`;
    });

    let html = `<div class="grid ${editable ? "" : "readonly"}">${rows}</div>`;
    if (!days.some((blocks) => blocks.length) && !draft) html += `<div class="notice">${esc(this._t("noSchedule"))}</div>`;
    html += this._renderSelection(days, editable);
    html += this._renderCopy(editable);
    if (error) html += `<div class="message error" role="alert">${esc(error.text)}</div>`;
    if (draft) html += this._renderSaveBar(draft, !!error);
    return html;
  }

  _labelFits(start, end) {
    return ((end - start) / model.MINUTES_PER_DAY) * (this._trackWidth || 300) >= 68;
  }

  _renderSelection(days, editable) {
    if (!this._selected || !editable) return "";
    const block = days[this._selected.day]?.[this._selected.index];
    if (!block) return "";
    const options = (from, to, value) => {
      let html = "";
      for (let minute = from; minute <= to; minute += model.GRID) {
        html += `<option value="${minute}" ${minute === value ? "selected" : ""}>${model.formatTime(minute)}</option>`;
      }
      return html;
    };
    const dayName = this._weekday(this._selected.day);
    return `<div class="panel" data-panel="selection">
      <strong>${esc(dayName)}</strong>
      <label>${esc(this._t("start"))} <select data-action="block-start">${options(0, block[1] - model.GRID, block[0])}</select></label>
      <label>${esc(this._t("end"))} <select data-action="block-end">${options(block[0] + model.GRID, model.MINUTES_PER_DAY, block[1])}</select></label>
      <button class="action" data-action="delete-block">${esc(this._t("remove"))}</button>
    </div>`;
  }

  _renderCopy(editable) {
    if (!this._copy || !editable) return "";
    const from = this._copy.from;
    const checks = model.WEEKDAYS.map((_, index) =>
      index === from
        ? ""
        : `<label><input type="checkbox" data-action="copy-target" value="${index}" ${this._copy.targets.has(index) ? "checked" : ""}>${esc(this._weekday(index, "short"))}</label>`,
    ).join("");
    return `<div class="panel" data-panel="copy">
      <span class="grow">${esc(this._t("copyTo", { day: this._weekday(from) }))}</span>
      <div class="checks">${checks}</div>
      <button class="action" data-action="copy-preset" data-preset="workdays">${esc(this._t("workdays"))}</button>
      <button class="action" data-action="copy-preset" data-preset="all">${esc(this._t("allDays"))}</button>
      <button class="action primary" data-action="copy-apply" ${this._copy.targets.size ? "" : "disabled"}>${esc(this._t("apply"))}</button>
      <button class="action" data-action="copy-cancel">${esc(this._t("cancel"))}</button>
    </div>`;
  }

  _renderSaveBar(draft, invalid) {
    const stale = draft.base !== JSON.stringify(this._currentSchedule());
    const others = this._linked ? [] : this._rooms.filter((room) => room.id !== this._roomId);
    const targets = others.length
      ? `<span class="grow">${esc(this._t("alsoFor"))}</span><div class="checks">${others
          .map(
            (room) =>
              `<label><input type="checkbox" data-action="save-target" value="${esc(room.id)}" ${this._saveTargets.has(room.id) ? "checked" : ""}>${esc(room.name)}</label>`,
          )
          .join("")}</div>`
      : "";
    const staleHtml = stale
      ? `<div class="message warning grow" role="status">${esc(this._t("staleHint"))}<div class="buttons"><button class="action" data-action="discard">${esc(this._t("reload"))}</button></div></div>`
      : "";
    return `<div class="panel" data-panel="save">
      <strong class="grow">${esc(this._t("unsaved"))}</strong>
      ${staleHtml}
      ${targets}
      <button class="action primary" data-action="save" ${invalid || this._busy ? "disabled" : ""}>${esc(this._t("save"))}</button>
      <button class="action" data-action="discard" ${this._busy ? "disabled" : ""}>${esc(this._t("discard"))}</button>
    </div>`;
  }

  _hourOptions(selected) {
    let html = "";
    for (let hour = 0; hour < 24; hour += 1) {
      html += `<option value="${hour}" ${hour === selected ? "selected" : ""}>${String(hour).padStart(2, "0")}:00</option>`;
    }
    return html;
  }

  _whenFields(name, value, label) {
    return `<label>${esc(label)}<span class="when-fields">
      <input type="date" data-form="${name}-date" value="${esc(value.date)}" required>
      <select data-form="${name}-hour" aria-label="${esc(label)}">${this._hourOptions(value.hour)}</select></span></label>`;
  }

  _ensureForms() {
    const now = Date.now();
    if (!this._holidayForm) {
      const start = model.tomorrow(now, this._timeZone);
      this._holidayForm = { start, end: { date: model.addDays(start.date, 7), hour: 0 }, temperature: "", all: false };
    }
    if (!this._absence) {
      this._absence = { until: { date: model.tomorrow(now, this._timeZone).date, hour: 18 }, all: false };
    }
  }

  /** Rooms whose holidays the card shows and changes: all linked ones, else the shown one. */
  _holidayRooms() {
    const rooms = this._linked ? this._rooms : [this._room];
    return rooms.filter((room) => room && this._state("holiday", room));
  }

  /** The holidays of these rooms together. */
  _holidays() {
    const rooms = this._holidayRooms().map((room) => ({ name: room.name, state: this._state("holiday", room) }));
    const known = rooms.filter(({ state }) => Array.isArray(state.attributes.periods));
    return {
      count: rooms.length,
      knownCount: known.length,
      unknown: rooms.filter((room) => !known.includes(room)).map((room) => room.name),
      on: this._holidayRooms().some((room) => this._isAway(room)),
      periods: model.mergePeriods(known.map(({ name, state }) => ({ name, periods: model.parsePeriods(state.attributes.periods) }))),
    };
  }

  _isAway(room) {
    const state = this._state("holiday", room);
    return state.state === "on" || model.runningPeriod(model.parsePeriods(state.attributes.periods), Date.now()) !== null;
  }

  /**
   * Rooms a new absence is for. With a holiday running in some of them only the others: starting an
   * absence moves the end of a running holiday.
   */
  _absenceRooms() {
    const rooms = this._holidayRooms();
    if (!rooms.some((room) => this._isAway(room))) return rooms;
    return rooms.filter((room) => !this._isAway(room) && this._state("holiday", room).state !== "unavailable");
  }

  _knownHolidayTemperature(room = this._room) {
    const number = this._state("holidayTemperature", room);
    if (number && !["unknown", "unavailable", ""].includes(number.state)) return number.state;
    const temperature = this._state("holiday", room)?.attributes?.temperature;
    return temperature ?? null;
  }

  /** A room has no known temperature. Not while it cannot be read: the integration may remember one. */
  _holidayTemperatureRequired() {
    return this._holidayRooms().some(
      (room) => this._knownHolidayTemperature(room) === null && Array.isArray(this._state("holiday", room).attributes.periods),
    );
  }

  _renderHoliday() {
    const holidays = this._holidays();
    if (!holidays.count) return "";
    this._ensureForms();
    const running = model.runningPeriods(holidays.periods, Date.now());
    const multi = this._rooms.length > 1 && !this._linked;

    const items = holidays.periods
      .map((period) => {
        const text = `${this._formatMoment(period.start, { year: true })} – ${this._formatMoment(period.end, { year: true })}`;
        const badge = running.includes(period) ? `<span class="badge">${esc(this._t("running"))}</span>` : "";
        const only = period.rooms.length < holidays.knownCount ? `<span class="rooms">${esc(this._t("onlyIn", { rooms: period.rooms.join(", ") }))}</span>` : "";
        return `<li><span class="when">${esc(text)}</span>${badge}<button class="action" data-action="remove-holiday" data-start="${period.start}" data-end="${period.end}" ${this._busy ? "disabled" : ""}>${esc(this._t("removeHoliday"))}</button>${only}</li>`;
      })
      .join("");
    let list = items ? `<ul class="periods">${items}</ul>` : "";
    // Unknown periods are not the same as none
    if (holidays.unknown.length) {
      const text = holidays.knownCount ? this._t("unavailableRooms", { rooms: holidays.unknown.join(", ") }) : this._t("unavailable");
      list += `<div class="notice">${esc(text)}</div>`;
    } else if (!items) {
      list = `<div class="notice">${esc(this._t("noHolidays"))}</div>`;
    }

    // Linked rooms can differ: then one can end the running holidays and start one for the others
    const absent = this._absenceRooms();
    let absence = "";
    if (holidays.on) {
      absence = `<div class="panel"><span class="grow">${esc(this._t("absenceRunning"))}</span>
        ${multi ? `<label class="inline"><input type="checkbox" data-form="absence-all" ${this._absence.all ? "checked" : ""}>${esc(this._t("allRooms"))}</label>` : ""}
        <button class="action primary" data-action="end-absence" ${this._busy ? "disabled" : ""}>${esc(this._t("endAbsence"))}</button></div>`;
    }
    if (absent.length) {
      const only = absent.length < holidays.count ? `<span class="grow">${esc(this._t("linkedFor", { rooms: absent.map((room) => room.name).join(", ") }))}</span>` : "";
      absence += `<form data-form-name="absence" class="panel">${only}
        ${this._whenFields("absence-until", this._absence.until, this._t("absentUntil"))}
        ${multi ? `<label class="inline"><input type="checkbox" data-form="absence-all" ${this._absence.all ? "checked" : ""}>${esc(this._t("allRooms"))}</label>` : ""}
        <button class="action primary" type="button" data-action="start-absence" ${this._busy ? "disabled" : ""}>${esc(this._t("startAbsence"))}</button>
      </form>`;
    }

    const form = this._holidayForm;
    const required = this._holidayTemperatureRequired();
    // Name a fallback value only if it is the same for all rooms
    const values = this._holidayRooms().map((room) => this._knownHolidayTemperature(room));
    const same = values.every((value) => value !== null && Number(value) === Number(values[0]));
    let hint = this._t("temperatureUnknown");
    if (required) hint = this._t("temperatureRequired");
    else if (same) hint = this._t("temperatureOptional", { value: this._formatTemperature(values[0]) });
    const temperatureState = this._state("holidayTemperature")?.attributes || {};
    const addDisabled = this._busy || (required && form.temperature === "");
    const add = `<h3>${esc(this._t("addHoliday"))}</h3>
      <form data-form-name="holiday">
        ${this._whenFields("holiday-start", form.start, this._t("start"))}
        ${this._whenFields("holiday-end", form.end, this._t("end"))}
        <label>${esc(this._t("temperature"))}<span class="when-fields"><input type="number" inputmode="decimal" data-form="holiday-temperature"
          min="${esc(temperatureState.min ?? 8)}" max="${esc(temperatureState.max ?? 28)}" step="${esc(temperatureState.step ?? 0.5)}"
          value="${esc(form.temperature)}" ${required ? "required" : ""} aria-describedby="holiday-temperature-hint">°C</span></label>
        ${multi ? `<label class="inline"><input type="checkbox" data-form="holiday-all" ${form.all ? "checked" : ""}>${esc(this._t("allRooms"))}</label>` : ""}
        <button class="action primary" type="button" data-action="add-holiday" ${addDisabled ? "disabled" : ""}>${esc(this._t("add"))}</button>
        <span class="hint ${required ? "required" : ""}" id="holiday-temperature-hint">${esc(hint)}</span>
      </form>`;

    return `<h3>${esc(this._t("holidays"))}</h3>${list}${absence}${add}`;
  }

  _renderMessages() {
    let html = "";
    if (this._confirm) {
      html += `<div class="message warning" role="alertdialog">${esc(this._confirm.text)}<div class="buttons">
        <button class="action primary" data-action="confirm-yes">${esc(this._t("yes"))}</button>
        <button class="action" data-action="confirm-no">${esc(this._t("cancel"))}</button></div></div>`;
    }
    if (this._error) html += `<div class="message error" role="alert">${esc(this._error)}</div>`;
    return html || undefined;
  }

  // --- Actions --------------------------------------------------------------------------------

  async _call(domain, service, data, target) {
    this._busy = true;
    this._error = null;
    this._render();
    try {
      await this._hass.callService(domain, service, data, target);
      return true;
    } catch (err) {
      this._error = this._serviceError(err);
      return false;
    } finally {
      this._busy = false;
      this._refs = null;
      this._update();
      this._render();
    }
  }

  _edit(change) {
    const draft = this._draft(true);
    if (!draft) return;
    change(draft.days);
    draft.days = draft.days.map(model.sortBlocks);
    this._error = null;
    this._syncDrafts();
    this._render();
  }

  _selectBlock(day, block) {
    const index = this._days()[day].findIndex((b) => b[0] === block[0] && b[1] === block[1]);
    this._selected = index >= 0 ? { day, index } : null;
  }

  _replaceBlock(day, index, block) {
    this._edit((days) => {
      days[day][index] = block;
    });
    this._selectBlock(day, block);
    this._render();
    this._focusSelected();
  }

  _focusSelected() {
    if (!this._selected) return;
    const element = this.shadowRoot.querySelector(`.block[data-day="${this._selected.day}"][data-index="${this._selected.index}"]`);
    element?.focus();
  }

  _askConfirm(text, run) {
    this._confirm = { text, run };
    this._render();
  }

  _onClick(event) {
    const target = event.target.closest("[data-action]");
    if (!target || target.disabled) return;
    const action = target.dataset.action;
    const day = Number(target.dataset.day);
    switch (action) {
      case "tab":
        this._tab = target.dataset.tab;
        this._render();
        break;
      case "toggle-schedule":
        if (this._linked) {
          // Switch all to the opposite of the shown room, so differing rooms end up equal
          const on = this._state("switch")?.state === "on";
          this._call("switch", on ? "turn_off" : "turn_on", {}, { entity_id: this._targets("switch") });
        } else {
          this._call("switch", "toggle", {}, { entity_id: this._room.entities.switch });
        }
        break;
      case "add": {
        if (!this._editable()) return;
        const block = model.freeBlock(this._days()[day]);
        if (!block) return;
        this._edit((days) => days[day].push(block));
        this._selectBlock(day, block);
        this._render();
        this._focusSelected();
        break;
      }
      case "copy":
        this._copy = { from: day, targets: new Set() };
        this._render();
        break;
      case "copy-preset": {
        const all = target.dataset.preset === "all" ? [0, 1, 2, 3, 4, 5, 6] : [0, 1, 2, 3, 4];
        this._copy.targets = new Set(all.filter((index) => index !== this._copy.from));
        this._render();
        break;
      }
      case "copy-apply": {
        const { from, targets } = this._copy;
        this._copy = null;
        this._edit((days) => {
          const copied = model.copyDay(days, from, [...targets]);
          days.splice(0, 7, ...copied);
        });
        break;
      }
      case "copy-cancel":
        this._copy = null;
        this._render();
        break;
      case "delete-block":
        this._deleteSelected();
        break;
      case "save":
        this._save();
        break;
      case "discard":
        this._drafts.delete(this._roomId);
        this._selected = null;
        this._copy = null;
        this._error = null;
        this._render();
        break;
      case "remove-holiday": {
        const start = Number(target.dataset.start);
        const end = Number(target.dataset.end);
        const holidays = this._holidays();
        const period = holidays.periods.find((p) => p.start === start && p.end === end);
        if (!period) return;
        let text = `${this._formatMoment(start, { year: true })} – ${this._formatMoment(end, { year: true })}`;
        if (period.rooms.length < holidays.knownCount) text += ` (${period.rooms.join(", ")})`;
        // Only rooms with exactly this period: one with the same start and another end keeps its own
        const same = (p) => p.start === start && p.end === end;
        const entity = this._holidayRooms()
          .filter((room) => model.parsePeriods(this._state("holiday", room).attributes.periods).some(same))
          .map((room) => room.entities.schedule);
        // The exact start with the time: other periods of the same day stay
        const exactStart = model.serviceTime(model.zonedTime(start, this._timeZone));
        this._askConfirm(this._t("confirmRemoveHoliday", { period: text }), () =>
          this._call(DOMAIN, "clear_holidays", { start: exactStart }, { entity_id: entity }),
        );
        break;
      }
      case "add-holiday":
        this._addHoliday();
        break;
      case "start-absence":
        this._startAbsence();
        break;
      case "end-absence":
        this._call(DOMAIN, "end_absence", {}, { entity_id: this._holidayTargets(this._absence?.all) });
        break;
      case "confirm-yes": {
        const run = this._confirm?.run;
        this._confirm = null;
        this._render();
        run?.();
        break;
      }
      case "confirm-no":
        this._confirm = null;
        this._sections = {};
        this._render();
        break;
      default:
        break;
    }
  }

  _onChange(event) {
    const target = event.target;
    const action = target.dataset.action;
    if (action === "room") {
      const next = target.value;
      const switchRoom = () => {
        this._drafts.delete(this._roomId);
        this._roomId = next;
        this._selected = null;
        this._copy = null;
        this._saveTargets = new Set();
        this._error = null;
        this._refs = null;
        this._update();
      };
      if (this._drafts.has(this._roomId)) {
        const name = this._room.name;
        target.value = this._roomId;
        this._askConfirm(this._t("confirmSwitchRoom", { room: name }), switchRoom);
      } else {
        switchRoom();
      }
    } else if (action === "temperature") {
      const value = Number(target.value);
      if (target.value === "" || !Number.isFinite(value)) return;
      this._call("number", "set_value", { value }, { entity_id: this._targets(target.dataset.role) });
    } else if (action === "block-start" || action === "block-end") {
      const { day, index } = this._selected;
      const block = [...this._days()[day][index]];
      if (action === "block-start") block[0] = Number(target.value);
      else block[1] = Number(target.value);
      this._replaceBlock(day, index, block);
    } else if (action === "copy-target") {
      const index = Number(target.value);
      if (target.checked) this._copy.targets.add(index);
      else this._copy.targets.delete(index);
      this._render();
    } else if (action === "save-target") {
      if (target.checked) this._saveTargets.add(target.value);
      else this._saveTargets.delete(target.value);
      this._render();
    } else if (target.dataset.form) {
      this._readForm(target);
      this._render();
    }
  }

  _onInput(event) {
    if (event.target.dataset.form) {
      this._readForm(event.target);
      // Keep the typed value without redrawing the field; update the add button only
      const button = this.shadowRoot.querySelector('[data-action="add-holiday"]');
      if (button) {
        const required = this._holidayTemperatureRequired();
        button.disabled = this._busy || (required && this._holidayForm.temperature === "");
      }
      this._sections.body = this._renderHoliday();
    }
  }

  _readForm(target) {
    this._ensureForms();
    const key = target.dataset.form;
    const value = target.type === "checkbox" ? target.checked : target.value;
    const [form, field, part] = key.split("-");
    if (form === "holiday") {
      if (field === "temperature") this._holidayForm.temperature = value;
      else if (field === "all") this._holidayForm.all = value;
      else this._holidayForm[field] = { ...this._holidayForm[field], [part]: part === "hour" ? Number(value) : value };
    } else if (form === "absence") {
      if (field === "all") this._absence.all = value;
      else this._absence.until = { ...this._absence.until, [part]: part === "hour" ? Number(value) : value };
    }
  }

  _holidayTargets(all) {
    return all || this._linked ?this._rooms.filter((room) => room.entities.holiday).map((room) => room.entities.schedule) : this._room.entities.schedule;
  }

  async _addHoliday() {
    const form = this._holidayForm;
    if (!form.start.date || !form.end.date) {
      this._error = this._t("dateRequired");
      this._render();
      return;
    }
    const data = { start: model.serviceTime(form.start), end: model.serviceTime(form.end) };
    if (form.temperature !== "") data.temperature = Number(form.temperature);
    const ok = await this._call(DOMAIN, "set_holiday", data, { entity_id: this._holidayTargets(form.all) });
    if (ok) {
      this._holidayForm = null;
      this._sections = {};
      this._render();
    }
  }

  async _startAbsence() {
    if (!this._absence.until.date) {
      this._error = this._t("dateRequired");
      this._render();
      return;
    }
    const ok = await this._call(
      DOMAIN,
      "start_absence",
      { until: model.serviceTime(this._absence.until) },
      { entity_id: this._linked ? this._absenceRooms().map((room) => room.entities.schedule) : this._holidayTargets(this._absence.all) },
    );
    if (ok) {
      this._absence = null;
      this._sections = {};
      this._render();
    }
  }

  async _save() {
    const draft = this._draft();
    if (!draft || this._ruleError(draft.days)) return;
    const ids = this._linked
      ? this._rooms.map((room) => room.id)
      : [this._roomId, ...[...this._saveTargets].filter((id) => this._rooms.some((room) => room.id === id))];
    const roomId = this._roomId;
    const waiting = { before: model.fromSchedule(this._currentSchedule()), saved: model.cloneDays(draft.days) };
    const ok = await this._call(DOMAIN, "set_schedule", { schedule: model.toSchedule(draft.days) }, { entity_id: ids });
    if (ok) {
      this._selected = null;
      this._saveTargets = new Set();
      this._awaitingSave.set(roomId, waiting);
      this._syncDrafts(); // the plan may have arrived while the action ran
      this._render();
    }
  }

  _deleteSelected() {
    if (!this._selected) return;
    const { day, index } = this._selected;
    this._selected = null;
    this._edit((days) => days[day].splice(index, 1));
  }

  _onDblClick(event) {
    const track = event.target.closest(".track");
    if (!track || event.target.closest(".block") || !this._editable()) return;
    const rect = track.getBoundingClientRect();
    const minute = ((event.clientX - rect.left) / rect.width) * model.MINUTES_PER_DAY;
    const day = Number(track.dataset.day);
    const block = model.blockAt(minute);
    this._edit((days) => days[day].push(block));
    this._selectBlock(day, block);
    this._render();
    this._focusSelected();
  }

  _onKeyDown(event) {
    const element = event.target.closest?.(".block");
    if (!element || !this._editable()) return;
    const day = Number(element.dataset.day);
    const index = Number(element.dataset.index);
    const block = this._days()[day][index];
    if (!block) return;
    let next = null;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      const delta = event.key === "ArrowLeft" ? -model.GRID : model.GRID;
      next = event.shiftKey ? model.resizeEnd(block, block[1] + delta) : model.moveBlock(block, delta);
    } else if (event.key === "Delete" || event.key === "Backspace") {
      event.preventDefault();
      this._selected = { day, index };
      this._deleteSelected();
      return;
    } else if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      this._selected = { day, index };
      this._render();
      this._focusSelected();
      return;
    }
    if (next) {
      event.preventDefault();
      this._replaceBlock(day, index, next);
    }
  }

  _onPointerDown(event) {
    const element = event.target.closest(".block");
    if (!element || event.button > 0 || !this._editable()) return;
    const track = element.closest(".track");
    const day = Number(element.dataset.day);
    const index = Number(element.dataset.index);
    const block = this._days()[day][index];
    if (!block) return;
    event.preventDefault();
    element.focus({ preventScroll: true });
    // The focus can leave a temperature field: its change is sent at once and redraws the grid
    if (!element.isConnected || !this._editable()) return;
    const part = event.target.closest(".handle")?.dataset.part || "move";
    const rect = track.getBoundingClientRect();
    // Before _drag is set: it throws when the pointer is gone, and _drag stops the redrawing
    element.setPointerCapture(event.pointerId);
    this._drag = { element, day, index, part, block, current: block, x: event.clientX, width: rect.width, moved: false };
    element.classList.add("dragging");
    const move = (moveEvent) => this._onPointerMove(moveEvent);
    const up = (upEvent) => {
      element.removeEventListener("pointermove", move);
      element.removeEventListener("pointerup", up);
      element.removeEventListener("pointercancel", up);
      this._onPointerUp(upEvent);
    };
    element.addEventListener("pointermove", move);
    element.addEventListener("pointerup", up);
    element.addEventListener("pointercancel", up);
  }

  _onPointerMove(event) {
    const drag = this._drag;
    if (!drag) return;
    const dx = event.clientX - drag.x;
    if (Math.abs(dx) > 3) drag.moved = true;
    if (!drag.moved) return;
    const minutes = (dx / drag.width) * model.MINUTES_PER_DAY;
    const [start, end] = drag.block;
    if (drag.part === "start") drag.current = model.resizeStart(drag.block, start + minutes);
    else if (drag.part === "end") drag.current = model.resizeEnd(drag.block, end + minutes);
    else drag.current = model.moveBlock(drag.block, minutes);
    const [newStart, newEnd] = drag.current;
    drag.element.style.left = `${(newStart / model.MINUTES_PER_DAY) * 100}%`;
    drag.element.style.width = `${((newEnd - newStart) / model.MINUTES_PER_DAY) * 100}%`;
    let label = drag.element.querySelector(".label");
    if (!label && this._labelFits(newStart, newEnd)) {
      label = document.createElement("span");
      label.className = "label";
      drag.element.append(label);
    }
    if (label) label.textContent = this._labelFits(newStart, newEnd) ? `${model.formatTime(newStart)}–${model.formatTime(newEnd)}` : "";
    drag.element.title = `${model.formatTime(newStart)}–${model.formatTime(newEnd)}`;
  }

  _onPointerUp() {
    const drag = this._drag;
    this._drag = null;
    if (!drag) return;
    drag.element.classList.remove("dragging");
    const [start, end] = this._days()[drag.day]?.[drag.index] || [];
    if (start !== drag.block[0] || end !== drag.block[1]) {
      // The plan changed during the drag: the block that was taken is not there any more
      this._selected = null;
      this._sections = {};
      this._refs = null;
      this._update();
    } else if (drag.moved && (drag.current[0] !== drag.block[0] || drag.current[1] !== drag.block[1])) {
      this._replaceBlock(drag.day, drag.index, drag.current);
    } else {
      this._selected = { day: drag.day, index: drag.index };
      this._refs = null;
      this._update();
      this._render();
      this._focusSelected();
    }
  }
}

// --- Editor -------------------------------------------------------------------------------------

class FritzThermostatCardEditor extends HTMLElement {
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
    return (TEXTS[languageOf(this._hass)] || TEXTS.en)[key];
  }

  _changed(entities) {
    const config = { ...this._config, entities };
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  async _render() {
    if (!this._hass) return;
    if (this._form) {
      this._form.data = { entities: this._config.entities || [] };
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
        { name: "entities", selector: { entity: { multiple: true, filter: { integration: DOMAIN, domain: "sensor" } } } },
      ];
      form.data = { entities: this._config.entities || [] };
      form.computeLabel = () => this._t("editorEntities");
      form.addEventListener("value-changed", (event) => this._changed(event.detail.value.entities || []));
      this.shadowRoot.replaceChildren(form);
      this._form = form;
      return;
    }
    this._renderFallback();
  }

  _renderFallback() {
    const registry = this._hass.entities || {};
    const ids = Object.values(registry)
      .filter((entry) => entry.platform === DOMAIN && entry.translation_key === "schedule")
      .map((entry) => entry.entity_id)
      .sort();
    const selected = new Set(this._config.entities || []);
    const checks = ids
      .map((id) => {
        const name = this._hass.states[id]?.attributes?.friendly_name || id;
        return `<label style="display:flex;gap:6px;align-items:center;min-height:32px"><input type="checkbox" value="${esc(id)}" ${selected.has(id) ? "checked" : ""}>${esc(name)}</label>`;
      })
      .join("");
    this.shadowRoot.innerHTML = `<div style="color:var(--primary-text-color)"><p>${esc(this._t("editorEntities"))}</p>${checks}</div>`;
    this.shadowRoot.querySelectorAll("input").forEach((input) =>
      input.addEventListener("change", () => {
        const entities = [...this.shadowRoot.querySelectorAll("input:checked")].map((checked) => checked.value);
        this._changed(entities);
      }),
    );
  }
}

// The frontend replaces window.customElements with a polyfill for scoped registries. This module
// can load before that; an element defined in the native registry then stays unknown to the
// polyfill, and Lovelace reports "Custom element doesn't exist". So define the elements once the
// app is defined, in the registry that is current then.
function defineElements() {
  const registry = window.customElements;
  if (!registry.get(CARD_TYPE)) registry.define(CARD_TYPE, FritzThermostatCard);
  if (!registry.get(EDITOR_TYPE)) registry.define(EDITOR_TYPE, FritzThermostatCardEditor);
}

if (window.customElements.get("home-assistant")) {
  defineElements();
} else {
  window.customElements.whenDefined("home-assistant").then(defineElements);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: "FRITZ!DECT Thermostat",
    description: "Weekly schedule, temperatures and holidays of FRITZ!DECT thermostats",
    preview: true,
    documentationURL: "https://github.com/tycho991/ha-fritz_thermostat",
  });
}
