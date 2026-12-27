// Tests for frontend/model.js. Run: node --test tests/frontend/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as model from "../../custom_components/fritzbox_thermostat_presets/frontend/model.js";

const fixture = (name) => JSON.parse(readFileSync(new URL(`../fixtures/${name}`, import.meta.url), "utf-8"));
const BERLIN = "Europe/Berlin";
const empty = () => model.WEEKDAYS.map(() => []);
const at = (hours, minutes = 0) => hours * 60 + minutes;

// --- Day format ------------------------------------------------------------------------------

test("day format to blocks and back", () => {
  const schedule = {
    monday: ["06:00-08:00", "17:00-22:00"],
    tuesday: [],
    wednesday: [],
    thursday: [],
    friday: ["22:00-24:00"],
    saturday: ["00:00-01:00"],
    sunday: [],
  };
  const days = model.fromSchedule(schedule);
  assert.deepEqual(days[0], [[360, 480], [1020, 1320]]);
  assert.deepEqual(days[4], [[1320, 1440]]);
  assert.deepEqual(model.toSchedule(days), schedule);
});

test("round trip of the plan of the fixture", () => {
  // fritz_to_days of tests/fixtures/thermostat_config.json
  const schedule = fixture("schedule_rules.json").cases.find((c) => c.name === "plan of the fixture").schedule;
  assert.deepEqual(model.toSchedule(model.fromSchedule(schedule)), schedule);
});

test("missing or unreadable attribute gives an empty week", () => {
  assert.deepEqual(model.fromSchedule(null), empty());
  assert.deepEqual(model.fromSchedule({ monday: ["junk", "06:00-07:00"] })[0], [[360, 420]]);
});

test("window across midnight is split", () => {
  const days = model.fromSchedule({ sunday: ["22:00-01:00"] });
  assert.deepEqual(days[6], [[1320, 1440]]);
  assert.deepEqual(days[0], [[0, 60]]);
});

test("toSchedule always has seven sorted days", () => {
  const days = empty();
  days[2] = [[600, 660], [60, 120]];
  const schedule = model.toSchedule(days);
  assert.deepEqual(Object.keys(schedule), model.WEEKDAYS);
  assert.deepEqual(schedule.wednesday, ["01:00-02:00", "10:00-11:00"]);
});

test("sameDays ignores order", () => {
  assert.ok(model.sameDays([[[60, 120], [0, 30]], [], [], [], [], [], []], [[[0, 30], [60, 120]], [], [], [], [], [], []]));
  assert.ok(!model.sameDays([[[0, 30]], [], [], [], [], [], []], empty()));
});

const week = (patch) => model.WEEKDAYS.map((_, index) => patch[index] || []);

test("samePlan joins touching blocks", () => {
  const joined = week({ 0: [[at(8), at(18)]] });
  const split = week({ 0: [[at(8), at(12)], [at(12), at(18)]] });
  assert.ok(model.samePlan(joined, split));
  assert.ok(!model.sameDays(joined, split)); // while editing the blocks stay as they are
  assert.ok(!model.samePlan(joined, week({ 0: [[at(8), at(17)]] })));
  assert.ok(!model.samePlan(joined, week({ 1: [[at(8), at(18)]] })));
});

test("samePlan joins across Sunday midnight", () => {
  const split = week({ 0: [[0, at(6)]], 6: [[at(22), 1440]] });
  assert.ok(model.samePlan(split, week({ 0: [[0, at(6)]], 6: [[at(22), 1440]] })));
  assert.ok(!model.samePlan(split, week({ 0: [[0, at(6)]], 6: [[at(21), 1440]] })));
  // The joined period gives the same plan whichever side the blocks lie on
  assert.ok(model.samePlan(week({ 0: [[0, at(6)], [at(8), at(9)]], 6: [[at(22), 1440]] }), week({ 0: [[0, at(6)], [at(8), at(9)]], 6: [[at(22), 1440]] })));
  assert.ok(!model.samePlan(week({ 0: [[0, at(6)]], 6: [[at(22), 1440]] }), week({ 0: [[at(1), at(6)]], 6: [[at(22), 1440]] })));
});

test("samePlan of permanent comfort", () => {
  const whole = model.WEEKDAYS.map(() => [[0, 1440]]);
  const cut = model.WEEKDAYS.map(() => [[0, at(12)], [at(12), 1440]]);
  assert.ok(model.samePlan(whole, cut));
  assert.ok(!model.samePlan(whole, week({ 0: [[0, 1440]] })));
});

// --- After saving (spec: Gespeicherter Plan trifft ein, Änderungen nach dem Speichern) --------

const BEFORE = week({ 0: [[at(8), at(18)]] });
const SAVED = week({ 0: [[at(8), at(12)], [at(12), at(18)], [at(19), at(20)]] }); // touching blocks plus one more
const ARRIVED = week({ 0: [[at(8), at(18)], [at(19), at(20)]] }); // the box joined the touching blocks

test("afterSave waits while the sensor is unavailable or still shows the old plan", () => {
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: null, draft: SAVED }), "wait");
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: BEFORE, draft: SAVED }), "wait");
  // An old plan written differently is still the old plan
  const written = week({ 0: [[at(8), at(10)], [at(10), at(18)]] });
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: written, draft: SAVED }), "wait");
});

test("afterSave drops the draft when the saved plan arrives, joined blocks included", () => {
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: ARRIVED, draft: SAVED }), "drop");
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: SAVED, draft: SAVED }), "drop");
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: ARRIVED, draft: null }), "drop");
});

test("afterSave keeps what was edited after saving", () => {
  const edited = week({ 0: [[at(8), at(12)], [at(12), at(18)], [at(19), at(20)]], 1: [[at(6), at(7)]] });
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: ARRIVED, draft: edited }), "rebase");
});

test("afterSave takes a third plan (change from outside) as arrived", () => {
  const other = week({ 3: [[at(5), at(6)]] });
  assert.equal(model.afterSave({ before: BEFORE, saved: SAVED, current: other, draft: SAVED }), "drop");
});

test("afterSave when saving changed nothing", () => {
  // The saved plan equals the old one: it has arrived at once
  const same = week({ 0: [[at(8), at(12)], [at(12), at(18)]] });
  assert.equal(model.afterSave({ before: BEFORE, saved: same, current: BEFORE, draft: same }), "drop");
});

// --- Editing (spec: Blöcke bearbeiten, Tag kopieren) ----------------------------------------

test("move by 37 minutes snaps to 06:30-08:30", () => {
  assert.deepEqual(model.moveBlock([at(6), at(8)], 37), [at(6, 30), at(8, 30)]);
});

test("move beyond the end of the day keeps the length", () => {
  assert.deepEqual(model.moveBlock([at(22), at(23, 30)], 120), [at(22, 30), at(24)]);
  assert.deepEqual(model.moveBlock([at(1), at(2)], -300), [0, at(1)]);
});

test("end dragged to shortly before 09:10 gives 09:15", () => {
  assert.deepEqual(model.resizeEnd([at(6), at(8)], at(9, 9)), [at(6), at(9, 15)]);
});

test("resizing keeps at least one grid step and the day", () => {
  assert.deepEqual(model.resizeEnd([at(6), at(8)], at(5)), [at(6), at(6, 15)]);
  assert.deepEqual(model.resizeEnd([at(6), at(8)], at(25)), [at(6), at(24)]);
  assert.deepEqual(model.resizeStart([at(6), at(8)], at(9)), [at(7, 45), at(8)]);
  assert.deepEqual(model.resizeStart([at(6), at(8)], -50), [0, at(8)]);
  assert.deepEqual(model.resizeStart([at(6), at(8)], at(5, 8)), [at(5, 15), at(8)]);
});

test("double click at 13:20 creates 13:15-14:15", () => {
  assert.deepEqual(model.blockAt(at(13, 20)), [at(13, 15), at(14, 15)]);
  assert.deepEqual(model.blockAt(at(23, 50)), [at(23), at(24)]);
});

test("plus finds the first free hour from 06:00, else from 00:00", () => {
  assert.deepEqual(model.freeBlock([]), [at(6), at(7)]);
  assert.deepEqual(model.freeBlock([[at(6), at(8)]]), [at(8), at(9)]);
  assert.deepEqual(model.freeBlock([[at(5), at(24)]]), [0, at(1)]);
  assert.deepEqual(model.freeBlock([[at(0, 30), at(24)]]), null);
  assert.deepEqual(model.freeBlock([[0, at(24)]]), null);
});

test("copy Monday to Tuesday to Friday replaces their blocks", () => {
  const days = empty();
  days[0] = [[at(6), at(8)], [at(17), at(22)]];
  days[1] = [[at(10), at(11)]];
  const copied = model.copyDay(days, 0, [1, 2, 3, 4, 0]);
  for (const index of [0, 1, 2, 3, 4]) assert.deepEqual(copied[index], days[0]);
  assert.deepEqual(copied[5], []);
  copied[1][0][0] = 0; // copies do not share arrays
  assert.equal(days[0][0][0], at(6));
});

// --- Rules (shared with schedule.py) ----------------------------------------------------------

for (const rule of fixture("schedule_rules.json").cases) {
  test(`rule case: ${rule.name}`, () => {
    const result = model.validateSchedule(rule.schedule);
    if (rule.error === null) {
      assert.equal(result, null);
    } else {
      assert.equal(result?.key, rule.error.key);
      assert.equal(result?.day, rule.error.day);
    }
  });
}

test("validate reports the overlapping window", () => {
  const days = empty();
  days[0] = [[at(6), at(8)], [at(7), at(9)]];
  assert.deepEqual(model.validate(days), { key: "overlapping_windows", day: "monday", window: "07:00-09:00" });
});

// --- Holidays ---------------------------------------------------------------------------------

const PERIODS = [
  { start: "2027-02-10T00:00:00+01:00", end: "2027-02-15T00:00:00+01:00" },
  { start: "2026-12-20T08:00:00+01:00", end: "2027-01-04T00:00:00+01:00" },
];

test("periods are sorted; running and next period", () => {
  const periods = model.parsePeriods(PERIODS);
  assert.equal(periods[0].start, Date.parse("2026-12-20T08:00:00+01:00"));
  const silvester = Date.parse("2026-12-31T23:30:00+01:00");
  assert.equal(model.runningPeriod(periods, silvester), periods[0]);
  assert.equal(model.nextPeriod(periods, silvester), periods[1]);
  const november = Date.parse("2026-11-29T20:00:00+01:00");
  assert.equal(model.runningPeriod(periods, november), null);
  assert.equal(model.nextPeriod(periods, november), periods[0]);
  // The end is exclusive
  assert.equal(model.runningPeriod(periods, Date.parse("2027-01-04T00:00:00+01:00")), null);
  assert.deepEqual(model.parsePeriods(null), []);
  assert.deepEqual(model.parsePeriods([{ start: "junk", end: null }]), []);
});

test("date of the start in the time zone of Home Assistant", () => {
  // 23:30 UTC on 19 December is already 20 December in Berlin
  assert.equal(model.dateKey(Date.parse("2026-12-19T23:30:00Z"), BERLIN), "2026-12-20");
  assert.equal(model.dateKey(Date.parse("2026-12-19T23:30:00Z"), "UTC"), "2026-12-19");
});

test("service time of a period start in the time zone of Home Assistant", () => {
  // 08:00 in Berlin is 07:00 UTC; the day and hour are those of Berlin, not of the browser
  const start = Date.parse("2026-12-20T07:00:00Z");
  assert.deepEqual(model.zonedTime(start, BERLIN), { date: "2026-12-20", hour: 8, minute: 0 });
  assert.equal(model.serviceTime(model.zonedTime(start, BERLIN)), "2026-12-20 08:00:00");
  assert.equal(model.serviceTime(model.zonedTime(start, "UTC")), "2026-12-20 07:00:00");
  // A period entered on the box can start at a quarter of an hour
  assert.equal(model.serviceTime(model.zonedTime(start + 15 * 60000, BERLIN)), "2026-12-20 08:15:00");
  // 23:30 UTC on 19 December is already 20 December in Berlin
  assert.equal(model.serviceTime(model.zonedTime(Date.parse("2026-12-19T23:30:00Z"), BERLIN)), "2026-12-20 00:30:00");
});

test("next full hour and tomorrow across New Year", () => {
  const now = Date.parse("2026-12-31T23:20:00+01:00");
  assert.deepEqual(model.nextFullHour(now, BERLIN), { date: "2027-01-01", hour: 0 });
  assert.deepEqual(model.tomorrow(now, BERLIN), { date: "2027-01-01", hour: 0 });
  assert.equal(model.serviceTime({ date: "2027-01-01", hour: 0 }), "2027-01-01 00:00:00");
});

test("next full hour on the day of a daylight saving change", () => {
  // 29 March 2026: 02:00 does not exist in Berlin, 01:30 CET is followed by 03:00 CEST
  assert.deepEqual(model.nextFullHour(Date.parse("2026-03-29T01:30:00+01:00"), BERLIN), { date: "2026-03-29", hour: 3 });
  // 25 October 2026: 02:00-03:00 happens twice
  assert.deepEqual(model.nextFullHour(Date.parse("2026-10-25T02:30:00+02:00"), BERLIN), { date: "2026-10-25", hour: 2 });
  assert.deepEqual(model.addDays("2026-03-28", 1), "2026-03-29");
});

test("isAfter compares date and hour in the time zone", () => {
  const now = Date.parse("2026-11-29T20:15:00+01:00");
  assert.ok(model.isAfter({ date: "2026-11-29", hour: 21 }, now, BERLIN));
  assert.ok(!model.isAfter({ date: "2026-11-29", hour: 20 }, now, BERLIN));
  assert.ok(model.isAfter({ date: "2026-12-01", hour: 0 }, now, BERLIN));
});

test("weekday and minute in Berlin, Monday first", () => {
  // 7 December 2026 is a Monday
  assert.deepEqual(model.weekdayMinute(Date.parse("2026-12-07T00:00:00+01:00"), BERLIN), { day: 0, minute: 0 });
  assert.deepEqual(model.weekdayMinute(Date.parse("2026-12-07T17:34:59+01:00"), BERLIN), { day: 0, minute: at(17, 34) });
  assert.deepEqual(model.weekdayMinute(Date.parse("2026-12-13T23:59:00+01:00"), BERLIN), { day: 6, minute: at(23, 59) });
  assert.equal(model.WEEKDAYS[model.weekdayMinute(Date.parse("2026-12-13T23:59:00+01:00"), BERLIN).day], "sunday");
});

test("weekday and minute across a daylight saving change", () => {
  // Sunday 29 March 2026: 01:59 CET is followed by 03:00 CEST
  assert.deepEqual(model.weekdayMinute(Date.parse("2026-03-29T01:59:00+01:00"), BERLIN), { day: 6, minute: at(1, 59) });
  assert.deepEqual(model.weekdayMinute(Date.parse("2026-03-29T01:00:00Z"), BERLIN), { day: 6, minute: at(3) });
});

test("weekday and minute follow the given time zone, not the device", () => {
  // Tuesday 01:00 in Berlin is still Monday 19:00 in New York
  const now = Date.parse("2026-12-08T01:00:00+01:00");
  assert.deepEqual(model.weekdayMinute(now, BERLIN), { day: 1, minute: at(1) });
  assert.deepEqual(model.weekdayMinute(now, "America/New_York"), { day: 0, minute: at(19) });
  assert.deepEqual(model.weekdayMinute(now, "UTC"), { day: 1, minute: at(0) });
});

// --- Climate entity → schedule sensor --------------------------------------------------------

const sensor = (entityId, uid, name) => ({ entityId, uniqueId: `${uid}_schedule`, deviceName: name });
const SENSORS = [
  sensor("sensor.bad_zeitplan", "12345 0000001", " FRITZ!DECT 301 Bad"),
  sensor("sensor.kueche_zeitplan", "12345 0000002", "FRITZ!DECT 301 Küche"),
];

test("AIN key ignores spaces and the unit suffix", () => {
  assert.equal(model.ainKey("12345 0000001"), "123450000001");
  assert.equal(model.ainKey("123450000001"), "123450000001");
  assert.equal(model.ainKey("12345 0000001-1"), "123450000001");
  assert.equal(model.ainKey(undefined), "");
  assert.equal(model.scheduleUid("12345 0000001_schedule"), "12345 0000001");
  assert.equal(model.scheduleUid("12345 0000001_comfort_temperature"), null);
  assert.equal(model.nameKey("  FRITZ!DECT 301 Bad "), "fritz!dect 301 bad");
});

test("schedule sensor by AIN, with and without spaces and suffix", () => {
  for (const uniqueId of ["12345 0000001", "123450000001", "12345 0000001-1"]) {
    const climate = { uniqueId, platform: "fritzbox", deviceName: "Anders benannt" };
    assert.deepEqual(model.matchSchedule({ climate, candidates: SENSORS }), { entity: "sensor.bad_zeitplan", reason: "ain" });
  }
});

test("explicit schedule_entity wins over the AIN, an invalid one is not replaced", () => {
  const climate = { uniqueId: "12345 0000001", platform: "fritzbox", deviceName: "FRITZ!DECT 301 Bad" };
  assert.deepEqual(model.matchSchedule({ explicit: "sensor.kueche_zeitplan", climate, candidates: SENSORS }), {
    entity: "sensor.kueche_zeitplan",
    reason: "explicit",
  });
  assert.deepEqual(model.matchSchedule({ explicit: "sensor.temperatur_bad", climate, candidates: SENSORS }), {
    entity: null,
    reason: "invalid",
  });
});

test("schedule sensor by device name, trimmed and case-insensitive", () => {
  const climate = { uniqueId: "99999 9999999", platform: "fritzbox", deviceName: "fritz!dect 301 bad" };
  assert.deepEqual(model.matchSchedule({ climate, candidates: SENSORS }), { entity: "sensor.bad_zeitplan", reason: "name" });
});

test("device name prefers the name given by the user", () => {
  assert.equal(model.deviceName({ name: "FRITZ!DECT 301 Bad", name_by_user: "Badezimmer" }), "Badezimmer");
  assert.equal(model.deviceName({ name: "FRITZ!DECT 301 Bad", name_by_user: null }), "FRITZ!DECT 301 Bad");
  assert.equal(model.deviceName(undefined), "");
  const candidates = [sensor("sensor.bad_zeitplan", "12345 0000001", model.deviceName({ name: "x", name_by_user: "Badezimmer" }))];
  const climate = { uniqueId: "", platform: "fritzbox", deviceName: "Badezimmer" };
  assert.equal(model.matchSchedule({ climate, candidates }).reason, "name");
});

test("two devices with the same name give no match", () => {
  const candidates = [...SENSORS, sensor("sensor.bad_2_zeitplan", "12345 0000003", "FRITZ!DECT 301 Bad")];
  const climate = { uniqueId: "99999 9999999", platform: "fritzbox", deviceName: "FRITZ!DECT 301 Bad" };
  assert.deepEqual(model.matchSchedule({ climate, candidates }), { entity: null, reason: "ambiguous" });
});

test("the AIN only counts for the AVM integration", () => {
  const climate = { uniqueId: "12345 0000001", platform: "other", deviceName: "Wohnzimmer" };
  assert.deepEqual(model.matchSchedule({ climate, candidates: SENSORS }), { entity: null, reason: "none" });
  assert.deepEqual(model.matchSchedule({ climate: null, candidates: SENSORS }), { entity: null, reason: "none" });
  assert.deepEqual(model.matchSchedule({ climate: { platform: "fritzbox" }, candidates: [] }), { entity: null, reason: "none" });
});

test("group members come from the attribute entity_id", () => {
  assert.deepEqual(model.groupMembers({ entity_id: ["climate.links", "climate.rechts", "climate.links"] }, "climate.wohnzimmer"), [
    "climate.links",
    "climate.rechts",
  ]);
  assert.deepEqual(model.groupMembers({ entity_id: ["climate.wohnzimmer", "sensor.x", 3] }, "climate.wohnzimmer"), []);
  assert.deepEqual(model.groupMembers({ temperature: 21 }, "climate.bad"), []);
  // Climate Group Helper without "expose member entities"
  assert.deepEqual(model.groupMembers({ member_entities: ["climate.links", "climate.rechts"] }, "climate.wohnzimmer"), [
    "climate.links",
    "climate.rechts",
  ]);
  assert.deepEqual(model.groupMembers({ entity_id: "climate.bad" }, "climate.x"), []);
  assert.deepEqual(model.groupMembers(undefined, "climate.x"), []);
});

const avm = (uniqueId, deviceName = "") => ({ platform: "fritzbox", uniqueId, deviceName });

test("a group gets the schedule sensors of all members", () => {
  const climates = [avm("12345 0000001"), avm("12345 0000002")];
  assert.deepEqual(model.matchSchedules({ climates, candidates: SENSORS }), {
    entities: ["sensor.bad_zeitplan", "sensor.kueche_zeitplan"],
    reason: "group",
  });
  // a single thermostat keeps the reason of matchSchedule
  assert.deepEqual(model.matchSchedules({ climates: [avm("12345 0000002")], candidates: SENSORS }), {
    entities: ["sensor.kueche_zeitplan"],
    reason: "ain",
  });
  // members that end up at the same sensor count once
  assert.deepEqual(model.matchSchedules({ climates: [avm("12345 0000001"), avm("123450000001-1")], candidates: SENSORS }).entities, [
    "sensor.bad_zeitplan",
  ]);
});

test("a group without a sensor for every member gets none", () => {
  const climates = [avm("12345 0000001"), avm("99999 0000009")];
  assert.deepEqual(model.matchSchedules({ climates, candidates: SENSORS }), { entities: [], reason: "none" });
  const twins = [sensor("sensor.a", "1", "Bad"), sensor("sensor.b", "2", "Bad")];
  assert.deepEqual(model.matchSchedules({ climates: [avm("x", "Bad"), avm("12345 0000001")], candidates: [...twins, ...SENSORS] }), {
    entities: [],
    reason: "ambiguous",
  });
  assert.deepEqual(model.matchSchedules({ climates: [], candidates: SENSORS }), { entities: [], reason: "none" });
});

test("schedule_entity as entity id or list", () => {
  const climates = [avm("12345 0000001"), avm("12345 0000002")];
  assert.deepEqual(model.matchSchedules({ explicit: "sensor.kueche_zeitplan", climates, candidates: SENSORS }), {
    entities: ["sensor.kueche_zeitplan"],
    reason: "explicit",
  });
  assert.deepEqual(
    model.matchSchedules({ explicit: ["sensor.kueche_zeitplan", "sensor.bad_zeitplan", ""], climates, candidates: SENSORS }),
    { entities: ["sensor.kueche_zeitplan", "sensor.bad_zeitplan"], reason: "explicit" },
  );
  assert.deepEqual(model.matchSchedules({ explicit: ["sensor.bad_zeitplan", "sensor.temperatur_bad"], climates, candidates: SENSORS }), {
    entities: [],
    reason: "invalid",
    invalid: "sensor.temperatur_bad",
  });
  assert.equal(model.matchSchedules({ explicit: [], climates, candidates: SENSORS }).reason, "group");
});

test("mergePeriods joins equal periods of several rooms and keeps the others", () => {
  const periods = model.mergePeriods([
    { name: "left", periods: [{ start: 20, end: 30 }] },
    { name: "right", periods: [{ start: 10, end: 15 }, { start: 20, end: 30 }, { start: 20, end: 40 }] },
  ]);
  assert.deepEqual(periods, [
    { start: 10, end: 15, rooms: ["right"] },
    { start: 20, end: 30, rooms: ["left", "right"] },
    { start: 20, end: 40, rooms: ["right"] },
  ]);
});

test("runningPeriods returns every period running at a moment", () => {
  const periods = [{ start: 10, end: 20 }, { start: 10, end: 40 }, { start: 30, end: 50 }];
  assert.deepEqual(model.runningPeriods(periods, 15), [periods[0], periods[1]]);
  assert.deepEqual(model.runningPeriods(periods, 40), [periods[2]]);
  assert.deepEqual(model.runningPeriods(periods, 5), []);
});
