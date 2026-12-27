// Pure logic of the thermostat card: weekly schedule and holidays. No DOM, no Home Assistant.
// The schedule rules follow schedule.py; tests/fixtures/schedule_rules.json keeps both in line.

export const WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
export const MINUTES_PER_DAY = 24 * 60;
export const MINUTES_PER_WEEK = 7 * MINUTES_PER_DAY;
export const GRID = 15;
export const MAX_SWITCHES_PER_DAY = 4;
export const NEW_BLOCK_MINUTES = 60;

const WINDOW_RE = /^\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s*$/;

// --- Weekly schedule -------------------------------------------------------------------------

export function formatTime(minutes) {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return `${String(hours).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
}

export function formatWindow([start, end]) {
  return `${formatTime(start)}-${formatTime(end)}`;
}

/** Check "HH:MM-HH:MM" like schedule.py: [start, end] minutes of the day or {error} with the
 * translation key. An end before the start lies on the next day (end > 1440). */
export function checkWindow(window) {
  const match = typeof window === "string" ? WINDOW_RE.exec(window) : null;
  if (!match) return { error: "invalid_window" };
  const [startH, startM, endH, endM] = match.slice(1).map(Number);
  if (startH > 23 || startM > 59 || endH > 24 || endM > 59 || (endH === 24 && endM !== 0)) {
    return { error: "invalid_window" };
  }
  const start = startH * 60 + startM;
  let end = endH * 60 + endM;
  if (start % GRID || end % GRID) return { error: "not_on_grid" };
  if (start === end) return { error: "invalid_window" };
  if (end < start) end += MINUTES_PER_DAY;
  return [start, end];
}

/** Parse "HH:MM-HH:MM" into [start, end] minutes of the day, or null. */
export function parseWindow(window) {
  const checked = checkWindow(window);
  return Array.isArray(checked) ? checked : null;
}

/** Blocks per weekday (index 0 = Monday) from the day format of the sensor attribute
 * `schedule`. Windows across midnight are split; unreadable windows are skipped. */
export function fromSchedule(schedule) {
  const days = WEEKDAYS.map(() => []);
  if (!schedule || typeof schedule !== "object") return days;
  WEEKDAYS.forEach((day, index) => {
    const windows = Array.isArray(schedule[day]) ? schedule[day] : [];
    for (const window of windows) {
      const parsed = parseWindow(window);
      if (!parsed) continue;
      const [start, end] = parsed;
      if (end > MINUTES_PER_DAY) {
        days[index].push([start, MINUTES_PER_DAY]);
        days[(index + 1) % 7].push([0, end - MINUTES_PER_DAY]);
      } else {
        days[index].push([start, end]);
      }
    }
  });
  return days.map(sortBlocks);
}

/** Day format with all seven weekdays, as set_schedule expects it. */
export function toSchedule(days) {
  const schedule = {};
  WEEKDAYS.forEach((day, index) => {
    schedule[day] = sortBlocks(days[index] || []).map(formatWindow);
  });
  return schedule;
}

export function sortBlocks(blocks) {
  return [...blocks].map((block) => [block[0], block[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
}

export function cloneDays(days) {
  return days.map((blocks) => blocks.map((block) => [block[0], block[1]]));
}

export function sameDays(a, b) {
  return JSON.stringify(toSchedule(a)) === JSON.stringify(toSchedule(b));
}

/** The comfort periods of a plan as week minutes: sorted, touching blocks joined, also across
 * Sunday midnight. A comfort period around the whole week is [0, MINUTES_PER_WEEK]. */
function comfortPeriods(days) {
  const pieces = [];
  days.forEach((blocks, index) => {
    for (const [start, end] of blocks || []) pieces.push([start + index * MINUTES_PER_DAY, end + index * MINUTES_PER_DAY]);
  });
  pieces.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const periods = [];
  for (const [start, end] of pieces) {
    const last = periods[periods.length - 1];
    if (last && start <= last[1]) last[1] = Math.max(last[1], end);
    else periods.push([start, end]);
  }
  if (periods.length > 1 && periods[0][0] === 0 && periods[periods.length - 1][1] === MINUTES_PER_WEEK) {
    const first = periods.shift();
    periods[periods.length - 1][1] = MINUTES_PER_WEEK + first[1];
  }
  return periods;
}

/** Whether two plans give the same comfort periods. The Fritzbox joins touching blocks, so
 * 08:00-12:00 + 12:00-18:00 and 08:00-18:00 are the same plan. `sameDays` compares the blocks
 * literally and is the right one while editing. */
export function samePlan(a, b) {
  return JSON.stringify(comfortPeriods(a)) === JSON.stringify(comfortPeriods(b));
}

/** What to do with the draft of a room after it was saved and before the saved plan has arrived
 * in the sensor. All plans are in the block format of `fromSchedule`:
 * - before: the plan of the sensor before saving, saved: the plan that was sent,
 * - current: the plan of the sensor now, or null if it has none (unavailable),
 * - draft: the plan being edited now, or null.
 * Returns "wait" (not arrived yet), "drop" (arrived, nothing was edited since) or "rebase"
 * (arrived, the user kept editing: keep the draft, the arrived plan is its new base). */
export function afterSave({ before, saved, current, draft }) {
  if (!current) return "wait";
  if (samePlan(current, before) && !samePlan(saved, before)) return "wait";
  if (!draft || sameDays(draft, saved)) return "drop";
  return "rebase";
}

export function snap(minutes) {
  return Math.round(minutes / GRID) * GRID;
}

function clamp(value, low, high) {
  return Math.min(Math.max(value, low), high);
}

/** Move a block by a distance in minutes; it snaps to the grid, keeps its length and stays
 * within the day. */
export function moveBlock([start, end], delta) {
  const length = end - start;
  const newStart = clamp(snap(start + delta), 0, MINUTES_PER_DAY - length);
  return [newStart, newStart + length];
}

/** Move the start of a block to a minute of the day (snapped, at least one grid step long). */
export function resizeStart([start, end], minute) {
  return [clamp(snap(minute), 0, end - GRID), end];
}

/** Move the end of a block to a minute of the day (snapped, at least one grid step long). */
export function resizeEnd([start, end], minute) {
  return [start, clamp(snap(minute), start + GRID, MINUTES_PER_DAY)];
}

/** New block of one hour at a clicked minute: starts at the quarter hour below. */
export function blockAt(minute) {
  const start = clamp(Math.floor(minute / GRID) * GRID, 0, MINUTES_PER_DAY - NEW_BLOCK_MINUTES);
  return [start, start + NEW_BLOCK_MINUTES];
}

/** First free hour of a day from 06:00, else from 00:00; null if there is none. */
export function freeBlock(blocks) {
  const free = (start) =>
    blocks.every(([s, e]) => start + NEW_BLOCK_MINUTES <= s || start >= e);
  const candidates = [];
  for (let start = 6 * 60; start <= MINUTES_PER_DAY - NEW_BLOCK_MINUTES; start += GRID) candidates.push(start);
  for (let start = 0; start < 6 * 60; start += GRID) candidates.push(start);
  const start = candidates.find(free);
  return start === undefined ? null : [start, start + NEW_BLOCK_MINUTES];
}

/** Copy the blocks of one day to other days, replacing their blocks. */
export function copyDay(days, from, targets) {
  const result = cloneDays(days);
  for (const target of targets) {
    if (target !== from) result[target] = cloneDays([days[from]])[0];
  }
  return result;
}

/** First rule violation of a plan, or null. Same order and rules as days_to_fritz in
 * schedule.py: {key, day, window} with key = translation key of the integration. */
export function validate(days) {
  const pieces = [];
  for (let index = 0; index < 7; index += 1) {
    const day = WEEKDAYS[index];
    for (const block of days[index] || []) {
      const [start, end] = block;
      const window = formatWindow([start, end]);
      if (start >= end || start < 0 || end > MINUTES_PER_DAY) return { key: "invalid_window", day, window };
      if (start % GRID || end % GRID) return { key: "not_on_grid", day, window };
      pieces.push([start + index * MINUTES_PER_DAY, end + index * MINUTES_PER_DAY, day, window]);
    }
  }
  if (!pieces.length) return { key: "no_comfort", day: null, window: null };

  // Sorted like Python tuples: start, end, day name, window text
  pieces.sort((a, b) => a[0] - b[0] || a[1] - b[1] || compare(a[2], b[2]) || compare(a[3], b[3]));
  const intervals = [];
  let previousEnd = -1;
  for (const [start, end, day, window] of pieces) {
    if (start < previousEnd) return { key: "overlapping_windows", day, window };
    if (intervals.length && start === intervals[intervals.length - 1][1]) {
      intervals[intervals.length - 1][1] = end; // touching windows form one comfort period
    } else {
      intervals.push([start, end]);
    }
    previousEnd = end;
  }

  if (intervals.length === 1 && intervals[0][0] === 0 && intervals[0][1] === MINUTES_PER_WEEK) return null;
  if (intervals.length > 1 && intervals[0][0] === 0 && intervals[intervals.length - 1][1] === MINUTES_PER_WEEK) {
    const first = intervals.shift(); // comfort period across Sunday midnight
    intervals[intervals.length - 1][1] = first[1];
  }
  const switches = [];
  for (const [start, end] of intervals) {
    switches.push([start, "comfort"], [end % MINUTES_PER_WEEK, "reduced"]);
  }
  for (let index = 0; index < 7; index += 1) {
    for (const preset of ["comfort", "reduced"]) {
      const count = switches.filter(
        ([time, kind]) => Math.floor(time / MINUTES_PER_DAY) === index && kind === preset,
      ).length;
      if (count > MAX_SWITCHES_PER_DAY) return { key: "too_many_switches", day: WEEKDAYS[index], window: null };
    }
  }
  return null;
}

/** Validate a plan given in the day format (strings), like the action set_schedule. */
export function validateSchedule(schedule) {
  for (const day of WEEKDAYS) {
    for (const window of schedule[day] || []) {
      const checked = checkWindow(window);
      if (!Array.isArray(checked)) return { key: checked.error, day, window: String(window) };
    }
  }
  return validate(fromSchedule(schedule));
}

function compare(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

// --- Holidays ----------------------------------------------------------------------------------

/** The periods of several rooms as one list, sorted; `rooms` names those that have a period. */
export function mergePeriods(rooms) {
  const merged = new Map();
  for (const { name, periods } of rooms) {
    for (const { start, end } of periods) {
      const key = `${start}-${end}`;
      if (!merged.has(key)) merged.set(key, { start, end, rooms: [] });
      merged.get(key).rooms.push(name);
    }
  }
  return [...merged.values()].sort((a, b) => a.start - b.start || a.end - b.end);
}

/** Periods of the attribute `periods` as {start, end} in milliseconds, sorted by start. */
export function parsePeriods(periods) {
  if (!Array.isArray(periods)) return [];
  return periods
    .map((period) => ({ start: Date.parse(period?.start), end: Date.parse(period?.end) }))
    .filter((period) => Number.isFinite(period.start) && Number.isFinite(period.end))
    .sort((a, b) => a.start - b.start);
}

export function runningPeriod(periods, now) {
  return runningPeriods(periods, now)[0] || null;
}

/** All periods that run at a moment; several rooms can have one each, with different ends. */
export function runningPeriods(periods, now) {
  return periods.filter((period) => period.start <= now && now < period.end);
}

export function nextPeriod(periods, now) {
  return periods.find((period) => period.start > now) || null;
}

const partFormatters = new Map();

/** Calendar parts of a moment in a time zone: {year, month, day, hour, minute}. */
export function zonedParts(ms, timeZone) {
  let formatter = partFormatters.get(timeZone);
  if (!formatter) {
    formatter = new Intl.DateTimeFormat("en-US", {
      timeZone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
    partFormatters.set(timeZone, formatter);
  }
  const parts = {};
  for (const { type, value } of formatter.formatToParts(new Date(ms))) {
    if (type !== "literal") parts[type] = Number(value);
  }
  return { year: parts.year, month: parts.month, day: parts.day, hour: parts.hour % 24, minute: parts.minute };
}

function pad(value) {
  return String(value).padStart(2, "0");
}

/** "YYYY-MM-DD" of a moment in a time zone. */
export function dateKey(ms, timeZone) {
  const { year, month, day } = zonedParts(ms, timeZone);
  return `${year}-${pad(month)}-${pad(day)}`;
}

/** Date plus days, both as "YYYY-MM-DD" (calendar arithmetic, no time zone involved). */
export function addDays(date, days) {
  const [year, month, day] = date.split("-").map(Number);
  const moved = new Date(Date.UTC(year, month - 1, day + days));
  return `${moved.getUTCFullYear()}-${pad(moved.getUTCMonth() + 1)}-${pad(moved.getUTCDate())}`;
}

/** Date and full hour of the next full hour after a moment, in a time zone. */
export function nextFullHour(now, timeZone) {
  const { minute } = zonedParts(now, timeZone);
  const next = now - (now % 60000) - minute * 60000 + 3600000;
  const parts = zonedParts(next, timeZone);
  return { date: dateKey(next, timeZone), hour: parts.hour };
}

/** Tomorrow 00:00 in a time zone, as date and hour. */
export function tomorrow(now, timeZone) {
  return { date: addDays(dateKey(now, timeZone), 1), hour: 0 };
}

/** Date, hour and minute of a moment in a time zone. */
export function zonedTime(ms, timeZone) {
  const { hour, minute } = zonedParts(ms, timeZone);
  return { date: dateKey(ms, timeZone), hour, minute };
}

/** Weekday and minute of the day of a moment in a time zone: day 0 = Monday (as WEEKDAYS),
 * minute 0–1439. */
export function weekdayMinute(ms, timeZone) {
  const { year, month, day, hour, minute } = zonedParts(ms, timeZone);
  const sundayFirst = new Date(Date.UTC(year, month - 1, day)).getUTCDay();
  return { day: (sundayFirst + 6) % 7, minute: hour * 60 + minute };
}

/** Local time for the holiday actions: "YYYY-MM-DD HH:MM:00" (Home Assistant reads it in its
 * own time zone). The minute is 0 unless given. */
export function serviceTime({ date, hour, minute = 0 }) {
  return `${date} ${pad(hour)}:${pad(minute)}:00`;
}

/** Whether date and hour lie after a moment, compared in the time zone. */
export function isAfter({ date, hour }, now, timeZone) {
  const current = zonedParts(now, timeZone);
  const key = `${date} ${pad(hour)}`;
  return key > `${dateKey(now, timeZone)} ${pad(current.hour)}`;
}

// --- Climate entity → schedule sensor (thermostat dial card) ----------------------------------

const AVM_PLATFORM = "fritzbox";
const SCHEDULE_SUFFIX = "_schedule";

/** AIN of a thermostat for comparing: no spaces, without the unit suffix "-1". */
export function ainKey(value) {
  return String(value ?? "")
    .replace(/\s+/g, "")
    .replace(/-1$/, "");
}

/** UID part of the unique_id of a schedule sensor ("<UID>_schedule"), null for other ids. */
export function scheduleUid(uniqueId) {
  const id = String(uniqueId ?? "");
  return id.endsWith(SCHEDULE_SUFFIX) ? id.slice(0, -SCHEDULE_SUFFIX.length) : null;
}

/** Device name for comparing: trimmed and lower case. */
export function nameKey(name) {
  return String(name ?? "")
    .trim()
    .toLowerCase();
}

/** Name of a device as shown in Home Assistant: the user's name first. */
export function deviceName(device) {
  return device?.name_by_user || device?.name || "";
}

function single(matches) {
  if (matches.length === 1) return { entity: matches[0].entityId };
  return matches.length > 1 ? { entity: null, ambiguous: true } : null;
}

/**
 * Schedule sensor for a climate entity of the AVM integration.
 *
 * explicit: entity id from `schedule_entity` or empty; climate: {uniqueId, platform, deviceName};
 * candidates: [{entityId, uniqueId, deviceName}] of all schedule sensors of this integration.
 * Returns {entity, reason} with reason explicit, ain, name, ambiguous, invalid or none.
 */
export function matchSchedule({ explicit, climate, candidates }) {
  const list = candidates || [];
  if (explicit) {
    return list.some((candidate) => candidate.entityId === explicit)
      ? { entity: explicit, reason: "explicit" }
      : { entity: null, reason: "invalid" };
  }
  if (climate?.platform === AVM_PLATFORM && climate.uniqueId) {
    const key = ainKey(climate.uniqueId);
    const found = single(list.filter((candidate) => {
      const uid = scheduleUid(candidate.uniqueId);
      return uid !== null && ainKey(uid) === key;
    }));
    if (found) return found.ambiguous ? { entity: null, reason: "ambiguous" } : { entity: found.entity, reason: "ain" };
  }
  const name = nameKey(climate?.deviceName);
  if (name) {
    const found = single(list.filter((candidate) => nameKey(candidate.deviceName) === name));
    if (found) return found.ambiguous ? { entity: null, reason: "ambiguous" } : { entity: found.entity, reason: "name" };
  }
  return { entity: null, reason: "none" };
}

/**
 * Members of a climate group: the climate entities in the attribute `entity_id` (groups of Home
 * Assistant, Climate Group Helper with "expose member entities") or `member_entities` (Climate
 * Group Helper, always set). Empty for a single thermostat.
 */
export function groupMembers(attributes, own) {
  const ids = [attributes?.entity_id, attributes?.member_entities].find(Array.isArray);
  if (!ids) return [];
  return [...new Set(ids.filter((id) => typeof id === "string" && id.startsWith("climate.") && id !== own))];
}

/**
 * Schedule sensors for a thermostat or a group of thermostats.
 *
 * explicit: `schedule_entity` as entity id, list of entity ids or empty; climates: one entry per
 * thermostat as for matchSchedule (the members of a group, or the single climate entity).
 * Returns {entities, reason} with reason explicit, ain, name, group, ambiguous, invalid or none;
 * with invalid also {invalid: <first wrong entry>}. A group only gets sensors when every member has one.
 */
export function matchSchedules({ explicit, climates, candidates }) {
  const list = candidates || [];
  const wanted = (Array.isArray(explicit) ? explicit : [explicit]).filter(Boolean);
  if (wanted.length) {
    const invalid = wanted.find((id) => !list.some((candidate) => candidate.entityId === id));
    return invalid ? { entities: [], reason: "invalid", invalid } : { entities: [...new Set(wanted)], reason: "explicit" };
  }
  const members = climates || [];
  if (!members.length) return { entities: [], reason: "none" };
  const results = members.map((climate) => matchSchedule({ explicit: "", climate, candidates: list }));
  if (results.some((result) => !result.entity)) {
    return { entities: [], reason: results.some((result) => result.reason === "ambiguous") ? "ambiguous" : "none" };
  }
  return { entities: [...new Set(results.map((result) => result.entity))], reason: members.length > 1 ? "group" : results[0].reason };
}
