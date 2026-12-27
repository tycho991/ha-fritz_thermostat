# FRITZ!Box timer and holiday notes

Notes on how the FRITZ! Smart Home REST API handles the weekly timer and holiday periods of
FRITZ!DECT radiator thermostats. Every finding names its source:

- **Spec**: official OpenAPI file for FRITZ!OS 8.20 (API 0.9.5). The 8.50 file (API 1.0.0)
  has the same timer and holiday schemas.
- **Others**: behaviour other projects report from real boxes (see [Sources](#sources)).
- **Own box**: checked on 2026-11-29 against a FRITZ!Box 7590 AX with FRITZ!OS 8.51 and
  FRITZ!DECT 301 (firmware 05.34) in a single-member group, see
  [Checks on the own box](#checks-on-the-own-box).

## Weekly timer

| Topic | Finding | Source |
|---|---|---|
| Location | `timer` is a top-level property of `configuration/units/{UID}`. Comfort/eco temperatures, `holidayPeriods` and `summerPeriod` live in `interfaces.thermostatInterface`. | Spec |
| Partial `PUT` | A `PUT` merges: a body with only `timer` leaves comfort/eco, `holidayPeriods` and `summerPeriod` unchanged; a body with only `comfortTemperature` leaves the timer unchanged. Success is HTTP 200 with `{}`. | Own box, Others (FRITZ!OS 8.21, 8.25) |
| `timerMode` | For thermostats only `disabled` and `weekly`. `disabled` gives full manual control. | Spec |
| `disabled` keeps the list? | **Yes.** `{"timerMode": "disabled"}` without `weekly` keeps the list; `disabled` with a list is accepted too. `{"timerMode": "weekly"}` without `weekly` switches back on with the kept list. | Own box |
| Entry | `{time, temperaturePreset}`, `time` = minutes since Monday 00:00, 0–10079, multiple of 15, no duplicates. `temperaturePreset`: `comfort`, `reduced` (`unknown` in the enum). | Spec |
| Count | Up to 4 comfort and 4 reduced switches per weekday, at most 56 entries. Even number of entries, except exactly one `comfort` entry at time 0 (always comfort). | Spec |
| Order | A switch must differ from the previous one (alternating presets). The box accepts sorted lists and **returns the list unsorted** (e.g. starting with Sunday 08:00), so compare lists sorted by `time`. | Spec, Own box |
| Always reduced | A single `reduced` entry is rejected (HTTP 400, code 2004). | Spec, Own box |
| Empty list | **Dangerous:** `{"timerMode": "weekly", "weekly": []}` is answered with HTTP 200, but the box then reports `timerMode: disabled` and an empty list, i.e. the schedule is gone. Never send an empty list. | Own box |
| Read after write | A `GET` right after the `PUT` already shows the new timer and the new `nextChange`. | Own box |
| `nextChange` | `thermostatInterface.nextChange = {changeTime: <Unix time>, temperatureChange: {mode, celsius}}` is the next switch according to the unit's own timer; `changeTime` is `null` while the timer is disabled. | Own box |
| Daylight saving time | Handled by the box. | Spec |

## Errors

| Topic | Finding | Source |
|---|---|---|
| Body | `{"errors": [{"code", "field", "message", "extension"}]}`. `field` is e.g. `time`, `timerMode` or `weekly[0].temperaturePreset` for timer errors; other projects report `->` as path separator, e.g. `holidayPeriods->temperature`. | Spec, Own box, Others |
| Examples | `time` not on the grid: code 1000, "bad value: timer.weekly.time '487' must either be 0 or dividable by 15 minutes for thermostats". Unknown preset: code 1000, "bad value: no valid timer.weekly.temperaturePreset found". Unknown `timerMode`: code 1000. Single `reduced` entry: code 2004, "item not valid: timer.weekly.temperaturePreset has to be set to comfort when setting only one item". | Own box |
| Codes | 1000–1009 value errors (1009 missing data), 2001 UID not found, 2004 item not valid, 2007 item conflict, 3001 no permission, 3005 not supported, 3006 busy, 4000 internal error. | Spec |
| HTTP status | Not documented. An invalid SID comes back as **HTTP 400 with code 3001** ("permission denied: /api/v0/smarthome/…"), not as 401/403. Other projects report the same for missing rights. | Own box, Others (FRITZ!OS 8.25) |
| Invalid SID ends the session | A request with a wrong, well-formed SID (e.g. `0123456789abcdef`) also invalidates the valid session of the same user: its next request gets 400/3001 too. `0000000000000000` does not do this. | Own box |

The integration therefore treats HTTP 400 with code 3001 like 401/403: it logs in again once and
then reports missing rights. Error messages show `message (field)` instead of the raw body.

## Groups

| Topic | Finding | Source |
|---|---|---|
| Representation | A group has its own unit (`isGroupUnit: true`, unit type `thermostatGroup`) with its own `timer` and `thermostatInterface` incl. `holidayPeriods`. Members carry `groupUid`. | Spec |
| Writing a member | "Controlling a thermostat that is part of a group via its individual interface in the unit will overwrite the status of all thermostat-members in a group." For the timer this is **not** the case: writing the member's timer leaves the group timer unchanged, so member and group can differ. | Spec, Own box |
| Effective timer | The member follows its **own** timer: after moving a switch in the member's timer, the member's `nextChange` moved, the group's did not. | Own box |
| User interface | For a thermostat in a group the Fritzbox user interface shows and edits the plan of the **group** ("Gruppe bearbeiten"). After `set_schedule` on the member the UI still showed the old plan, while the member already ran the new one (`nextChange` 21:00 instead of 20:00). | Own box |
| Editing the group | Whether saving the group in the UI overwrites the members' timers is not checked. Likely, since the UI edits the group's plan. | – |
| Deleting a group | `DELETE /configuration/groups/{UID}` (HTTP 200 `{}`) removes the group only: the members stay paired, keep their name, their own timer (incl. `timerMode`), comfort/eco, holiday and summer period; their `groupUid` becomes `""`. Not to be confused with `DELETE /configuration/devices/{UID}`, which unpairs a device. | Own box |
| Setups | Groups are common: in the own home every room is a thermostat group, also with only one member. | Own box |

## Holiday periods

| Topic | Finding | Source |
|---|---|---|
| Schema | `interfaces.thermostatInterface.holidayPeriods = {temperature: {mode, celsius}, periods: [{startTime, endTime, deleteAfterEndActive}]}`, at most 4 periods (more: HTTP 400, code 2002), one shared temperature (8–28 °C, 0.5 steps; outside: code 1002). | Spec, Own box |
| Time | Minutes since 1 January 00:00 without year; 29 February is always counted. `startTime` must be a multiple of 60 (else code 1000); maximum 526980 (31 Dec 23:00). | Spec, Own box |
| End | **`endTime` is an exact time, not "until the end of that day" as the spec says.** A period 00:00–17:00 today was inactive at 17:59; a period 17:00–18:00 was active and `nextChange` pointed to 18:00. An `endTime` of 10:00 is accepted and stored. | Own box |
| New Year | The box compares raw minutes: `startTime > endTime` spans New Year, also on the same day. 1 Dec 08:00 with `endTime` 1 Dec 00:00 is a period of almost a year (it overlaps a period in February). | Own box |
| Overlap | Overlapping periods are rejected (HTTP 400, code 2007, `item conflict: 'holidayPeriod #1' and 'holidayPeriod #2' are overlapping`). Overlap is checked in minutes: a period starting 3 Jan 10:00 next to one with `endTime` 3 Jan 00:00 is accepted. Periods must not overlap an enabled `summerPeriod` either (not checked on the own box: the test device has no summer period). | Spec, Own box |
| Partial `PUT` | Merges inside `holidayPeriods`: only `periods` keeps the temperature, only `temperature` keeps the periods. Comfort/eco, timer and summer period stay unchanged. | Own box |
| Temperature without periods | **Not stored**: `periods: []` resets the temperature to `mode: unknown`, also when a temperature is sent along. A `PUT` with periods but without a stored temperature fails with code 1009. `mode: unknown` cannot be written (code 1000). | Own box |
| `deleteAfterEndActive` | "TO BE DONE, NOT FUNCTIONAL"; `true` is accepted but stored as `false`. | Spec, Own box |
| Effect | A period starting in the current hour applies at once (`isHolidayActive: true`, set point = holiday temperature, `nextChange` = end of the period). Removing the running period returns to the plan at once. The device is not locked (`isLockedDeviceLocal` stays `false`). | Own box |
| Recurrence | Not documented and not checked (needs a period ending overnight); the integration deletes ended periods itself. | – |
| Status | `isHolidayActive` and `isSummertimeActive` are read-only in `overview/units` and the configuration. | Spec, Own box |

## Login

| Topic | Finding | Source |
|---|---|---|
| Block after failed logins | `login_sid.lua` returns `BlockTime`, the "time in seconds during which no further login attempt is allowed". The own box sends the field with the challenge (0 without a block). | [AVM technical note](https://fritz.support/resources/HTTP_Session-ID_EN.pdf), Own box |
| Correct credentials during a block | Not checked, it would lock the own box. Irrelevant for the integration: it makes no attempt while `BlockTime` is above 0. | – |
| Integration | Checks `BlockTime` of the challenge before answering (after a wrong answer the box reports a block itself, so only the value before tells the two apart). Rejected credentials are not sent again until the config entry is reloaded. | Change `fix-login-block` |

## Other

- Writing needs the right *FRITZ!Box Einstellungen* (`/configuration` requires `boxadmin` or
  `apps`). Rate limits are not documented.
- With `isConnected: false` the box may return last known or default values. Whether a `PUT`
  succeeds while the thermostat is out of reach is not documented.
- A `GET` right after a `PUT` shows the new timer (own box, thermostat connected).

### Known spec errors

- `summerPeriod`: "525600 → 31st December 23:00" is wrong; 525600 is 31 December 00:00.
- `holidayPeriods.endTime`: documented as day-only ("until the end of that day"); the box uses it as an exact time.
- 8.20 schema field `isAdaptiveRunning` vs. `isAdaptiveActive` in the examples (renamed in 8.50).
- No HTTP status codes are documented (see [Errors](#errors)).

## Checks on the own box

Done on 2026-11-29 with `tools/fritz_probe.py` and a small script on the same functions, against
one FRITZ!DECT 301 in a single-member group. The original timer was restored afterwards and
checked to be identical (same entries, same order); the group timer, comfort/eco, holiday and
summer period were unchanged throughout.

| Check | Result |
|---|---|
| FRITZ!OS / firmware | FRITZ!Box 7590 AX, FRITZ!OS 8.51 (`259.08.51`), FRITZ!DECT 301 firmware 05.34 |
| `PUT` with unchanged comfort temperature | HTTP 200 `{}`, timer unchanged |
| `PUT` with only `timer` | HTTP 200, comfort/eco, holiday and summer period unchanged |
| `GET` right after `PUT` | Shows the new timer immediately, also after 5 s |
| `disabled` without list | Accepted, list kept, `nextChange.changeTime` becomes `null` |
| `weekly` without list | Accepted, switches back on with the kept list |
| `disabled` with list | Accepted, list kept |
| `weekly` with empty list | HTTP 200, but timer becomes `disabled` with an empty list (schedule lost) |
| Invalid entries | HTTP 400, codes 1000 / 2004, see [Errors](#errors) |
| Invalid SID | HTTP 400, code 3001; also ends the valid session of the same user |
| Group | Member has `groupUid`; member and group timers are independent; the member follows its own timer |
| Group IDs | `UID` and `ain` of a group unit are equal (`grp…`), seen in the registry of an older install; a thermostat's `UID` has a suffix (`-1`) its `ain` does not |

### Real test in Home Assistant (ha-dev, HA 2026.10.2)

| Check | Result |
|---|---|
| Setup | Config flow works; four FRITZ!DECT 301 and the three thermostat groups appear as devices with comfort/eco, schedule sensor and switch |
| Sensor phase | Matches the clock and the plan (comfort until Sunday 20:00, next phase eco; another room eco until 17:00); a disabled plan without list shows `off` and no `schedule` |
| `get_schedule` | Returns the plan of the thermostat as comfort windows per weekday |
| `set_schedule` | Writes the new plan, response contains `previous`; comfort/eco unchanged; sensor shows the new plan and `next_change` right away; group timer unchanged |
| Restore with `previous` | Plan identical to the original (same entries; written sorted by time) |
| Switch off | Box reports `disabled` and keeps the list; switch off, sensor `off`, `schedule` still shown |
| Switch on | Box reports `weekly` with the unchanged original list; sensor back to the current phase |
| Fritzbox UI | Shows the plan of the group, see [Groups](#groups) |

### Holiday periods on the own box (change `add-holiday-absence`)

Done on 2026-11-29 between 17:56 and 18:00 against one FRITZ!DECT 301 without group and without
summer period, with a script on the functions of `tools/fritz_probe.py`. Each step wrote
`holidayPeriods` only; afterwards the holiday periods were empty again with `mode: unknown` as
before, comfort/eco, timer and summer period were unchanged throughout.

| Check | Result |
|---|---|
| Temperature and a future period (20 Dec 08:00 – 3 Jan) | HTTP 200 `{}`; stored with `deleteAfterEndActive: false`; other settings unchanged |
| Only `periods` / only `temperature` | Each keeps the other part |
| Temperature with `periods: []` | Temperature reset to `mode: unknown` |
| Period from the current full hour until today 00:00 | Accepted as a period across New Year (almost a year); active at once, set point 16 °C |
| Period 00:00–17:00 today, at 17:59 | Inactive |
| Period 17:00–18:00 today, at 17:59 | Active, set point 16 °C, `nextChange` 18:00 back to 20 °C |
| Remove the running period | Inactive at once, set point back to the plan |
| Overlap / 5 periods / `startTime` not on the hour / 30 °C | HTTP 400, codes 2007 / 2002 / 1000 / 1002 |
| Start on the end day of another (after its `endTime`), start the day after | Accepted |
| `endTime` 10:00, `startTime` 526980 | Accepted |
| `deleteAfterEndActive: true` | Accepted, stored as `false` |

### Real test of the holiday actions (ha-dev, HA 2026.10.2, change `add-holiday-absence`)

Done on 2026-11-29 at 18:50 against the same FRITZ!DECT 301, target the comfort entity of the
thermostat. Afterwards the holiday periods were empty with `mode: unknown` again; comfort/eco,
timer and summer period were unchanged.

| Check | Result |
|---|---|
| `start_absence` without temperature, none known | Refused: "… has no holiday temperature yet", nothing sent |
| `set_holiday` 20 Dec 08:00 – `2027-01-03`, 16 °C | Box: `startTime` 510240, `endTime` 4320, 16 °C; *Holiday active* off with the period 2026-12-20T08:00 – 2027-01-04T00:00; *Holiday temperature* 16 |
| `start_absence` until the next full hour, without temperature | Box: second period 18:00–19:00, temperature kept; *Holiday active* on right after the action |
| `end_absence` | Only the running period removed; *Holiday active* off right after the action |
| `clear_holidays` | Box without periods and temperature (`mode: unknown`); *Holiday temperature* keeps 16 (remembered) |
| Log | The previous periods of every write are logged; no errors |

### Real test of outages (ha-dev, change `harden-box-connection`)

On 2026-12-03 against the four thermostats of the box, read only (nothing was written). ha-dev ran
for 15 minutes normally; then the network of the container was disconnected for 12.5 minutes and
reconnected. The states of all entities of the integration were read every minute.

| Phase | Result |
|---|---|
| 15 minutes of normal polling | All 24 entities available; no warning or error of the integration in the log |
| Box not reachable, up to 10 minutes | Comfort, eco and *Holiday active* keep their values; one warning for the outage, the following failed polls only at debug level |
| Schedule poll in the outage (minute 4) | One warning per thermostat; schedule sensors, switches and holiday temperature stay available |
| After 11 minutes | Comfort, eco and *Holiday active* of all four thermostats `unavailable` (the coordinator logs one error); the schedule entities are still available (limit 25 minutes) |
| Network reconnected | All entities available again within 30 seconds; one message "recovered" for the overview and one per thermostat for the schedule |

No reauthentication was started and no "invalid authentication" or "unexpected error" appeared.
The 25-minute limit of the schedule entities is covered by the unit tests only.

### Real test of removing one of two periods of a day (ha-dev, change `fix-holiday-edge-cases`)

On 2026-12-03 against one FRITZ!DECT 301 without holiday periods. Periods and the result were read
from the states of the integration after each step; the box was not queried separately. Both periods
lie in the future, so the thermostat did not heat differently at any time.

| Step | Result |
|---|---|
| `set_holiday` 2027-02-10 08:00 – 10:00 with 16 °C, then 2027-02-10 12:00 – 2027-02-13 00:00 | Both accepted; *Holiday active* off, the attribute lists both periods |
| *Remove* on the first period in the card, confirmed | The card sent `clear_holidays` with `start: 2027-02-10 08:00:00`; only the period from 12:00 stayed |
| `clear_holidays` without `start` | No periods left, *Holiday active* off |

The thermostat has no holiday periods again; the box drops the temperature without periods, only the
integration remembers 16 °C. The test dashboard was deleted afterwards.

### Real test of the device page (ha-dev, change `fix-refresh-and-device-info`)

On 2026-12-03 against the four thermostats of the box, read only. The device page of every
thermostat was read from the device registry after the start and after reloading the integration.

| Step | Result |
|---|---|
| After the start | Manufacturer "AVM" (as the box reports it), model "FRITZ!Smart Thermo 301", model ID `0x60007`, firmware `05.34` for all four |
| After *Reload* | Unchanged |
| Log | No warning or error of the integration |

### Real test of hiding groups (ha-dev, HA 2026.10.2, change `hide-fritzbox-groups`)

The groups had already been deleted on the box (see [Groups](#groups)), so the old group devices
were no longer reported: they stayed unavailable after the update and could be removed with
*Delete device*; deleting a reported thermostat was refused by the integration. The four
thermostats kept their entities, `fritzbox_group` was empty for all of them. The automatic
removal of devices of groups the box still reports is covered by the unit tests only.

### Real test of the thermostat card (ha-dev, HA 2026.10.2, change `add-thermostat-card`)

On 2026-11-29 with one FRITZ!DECT 301 (UID ending in 742). Every step was done in the card with
headless Chrome (Playwright), the box was read directly after each step. The state was backed up
first and restored at the end; the final configuration matched the backup (timer, comfort and eco
temperature, summer and holiday periods). Duration 76 s.

| Step in the card | Result on the box |
|---|---|
| Drag the Monday block 08:00–18:00 one hour to the right, *Save* | `set_schedule`: comfort@540, reduced@1140, the other days unchanged; the card dropped its draft after the reload |
| Chip *Schedule active* off | `timerMode: disabled`; chip off, phase "Off" |
| Chip *Schedule active* on | `timerMode: weekly`; the card shows "from Mon 09:00 Comfort", i.e. the plan saved before |
| Comfort field +0.5 °C, Enter | `comfortTemperature` 20.5 °C |
| Plan holiday 20 Dec 08:00 – 4 Jan 00:00, 16 °C | `startTime` 510240, `endTime` 4320, 16 °C; list and chip "from 20.12., 08:00" |
| *Remove* that holiday, confirm | No periods, temperature `mode: unknown` |
| *Away now until* tomorrow 18:00 | Period from the current full hour (480780) to 482040, 16 °C (remembered), `isHolidayActive: true`; the card offers *End absence* |
| *End absence* | No periods, `isHolidayActive: false` |

No error was shown in the card. Error messages of rejected actions were checked separately with
a check that does not reach the box (`set_holiday` with the end before the start): the card shows
the translated text of the integration in German and English and keeps the form input.

### Check of the thermostat dial card (ha-dev, HA 2026.10.2, change `add-thermostat-dial-card`)

On 2026-11-30 with headless Chrome (Playwright). The AVM integration FRITZ!SmartHome (`fritzbox`)
was added to ha-dev through its config flow; it only reads the box. Nothing was written to the box.

| Check | Result |
|---|---|
| `unique_id` of the AVM climate entity vs. our schedule sensor | The climate `unique_id` is the AIN in the same form as our UID (with the space), the sensor has `<UID>_schedule`; the same on the production instance |
| Without the AVM integration | Card picker preview (stub `entity: ""`) and `entity: climate.<missing>` show the notice with FRITZ!SmartHome and `custom:fritz-thermostat-card`, no thermostat card, no button; light/dark, de/en |
| AVM entry added while the page is open | The notice turns into the thermostat card with the button, without a reload |
| Embedded card vs. `type: thermostat` with `name` and `show_current_as_primary` | Same title, same primary value, same size (410 × 386 px); ⋮ opens the more-info dialog of the climate entity |
| Missing `entity` / missing `loadCardHelpers` | Configuration error of Lovelace / notice instead of an empty area |
| Matching | Without `schedule_entity` by AIN; explicit `schedule_entity` wins; a sensor that is not a schedule sensor gives a hint and a disabled button; a failing `config/entity_registry/get` falls back to the device name |
| Button | No overlap with ⋮, the title text or the dial at 1280 and 360 px, light and dark; Tab reaches it, Enter opens the dialog |
| Dialog | Closes with ✕, Escape and a click on the backdrop, focus back on the button; full screen at 360 px without horizontal scrolling; no service call while opening and closing |
| Unsaved changes | A moved block survives closing and reopening, the button shows a dot and "unsaved changes"; *Discard* removes both; no `set_schedule` |
| Editor | Real edit dialog: climate picker filtered to the AVM integration, clearing `schedule_entity` removes the key from the YAML; the card picker suggests an AVM climate entity; the fallback without `ha-form` shows the three fields |
| Overall | Light/dark × 1280/360 px × de/en: labels and dialog in the language of the user, no overlap, no horizontal scrolling |
| HVAC mode "off" | No thermostat was off; with the state set to `off` in the browser only, the card shows "Aus" and the button stays free and enabled |

Real test on 2026-11-30 with one FRITZ!DECT 301 (UID ending in 742), approved for this thermostat:
the timer was backed up, the Monday block 08:00–18:00 was dragged one hour to the right in the
dialog of the dial card and saved. The box then had comfort@540 and reduced@1140 on Monday, the
other days and `timerMode: weekly` unchanged; the dialog stayed open, no error. The backup was
restored afterwards and matched (timer mode and weekly list). Duration 10 s.

Groups, added on 2026-11-30: a climate state `climate.test_gruppe` was set in ha-dev through
`POST /api/states` only, with the attribute `entity_id` listing two AVM climate entities. Every
`call_service` message was intercepted in the browser before it reached Home Assistant; a
subscription to `call_service` events confirmed that none arrived.

| Check | Result |
|---|---|
| Matching | The group gets the schedule sensors of both members (`group`); a single member still `ain`; a list in `schedule_entity` with a sensor that does not exist gives the hint with that entry and a disabled button |
| Dialog of the group | `fritz-thermostat-card` with both sensors, `linked: true` and the group's name as title; "Applies to …" under the title, no room select |
| Writes in the linked card | `set_schedule`, `number.set_value` (comfort) and `switch.turn_off` each go to both members in one call; no "for all rooms" checkboxes in the holiday tab, holiday targets are both sensors |
| Differences | With a different comfort value faked for one member, the notice names "Comfort" and the values of the first member are shown |
| Without `linked` | Room select, "Also save for" and `switch.toggle` for the shown room as before; `linked` with one room behaves like a single room |
| Editor | The climate picker offers the AVM climate entities and the group; `schedule_entity` is a multiple selector |
| Phone | 360 px light and dark, the dialog fills the screen without horizontal scrolling |

## Test against a simulated box

On 2026-12-27, for what cannot be tried on a real box without changing or locking it: a fresh Home
Assistant 2026.12.0 container with the integration, and a small stand-in for the FRITZ!Box in the
same container (`login_sid.lua` with PBKDF2 challenge and `BlockTime`, `overview/units`,
`overview/devices`, `configuration/units` with the merge rules for timer and holiday periods above).
The instance had no credentials of a real box. Cards were driven with Playwright.

| Check | Result |
|---|---|
| Linked card, holiday only on the second thermostat | Shown with its name, *Remove* deletes it on the box |
| Absence while the first one is on holiday | Only the second gets one; the running period keeps its end; both marked running, chip names the latest end; *End absence* ends both |
| Same start, different ends | Two rows; *Remove* deletes only the chosen one |
| Password changed on the box | Exactly one login with the old password, re-authentication requested, actions fail with `login_rejected`; after the new password the entities are back |
| Login block caused by another device | No login attempt during the block, no re-authentication, values kept; one successful login afterwards without the user |

After a password change the entities are unavailable, and Home Assistant skips actions on
unavailable entities silently (the call succeeds, nothing is sent).

A stand-in shows how the integration reacts, not how the box behaves: its rules are the findings and
assumptions of this file.

## Sources

- [FRITZ! Smart Home REST API, FRITZ!OS 8.20](https://fritz.support/resources/SmarthomeRestApiFRITZOS82.html)
  ([YAML](https://fritz.support/resources/SmarthomeRestApiFRITZOS82.yaml),
  [8.50 YAML](https://fritz.support/resources/SmarthomeRestApiFRITZOS85.yaml))
- [ByteSizedMarius/go-fritzbox-api](https://github.com/ByteSizedMarius/go-fritzbox-api):
  `smart/thermostat_handle.go`, `docs/hkr.md`; its "fixed" YAML only changes code generation,
  not the timer or holiday schemas
- [tomwellnitz/fritzos8-mcp](https://github.com/tomwellnitz/fritzos8-mcp): `rest.py`,
  `smarthome_config.py`, PR #43
- [christoh/FroniusMonitor](https://github.com/christoh/FroniusMonitor): notes on the
  FRITZ!Box REST API
- [elebree/fritzgate](https://github.com/elebree/fritzgate): `fritz_thermostat.cpp`

### Check of the two card fixes (headless Chrome, change `fix-card-edge-cases`)

On 2026-12-03 with the real files of both cards loaded into a static page in headless Chrome
(Playwright) with a simulated `hass`: the sensor states were set by the test and every service call
was recorded, not sent. No Home Assistant and no box were involved.

Leaving the view with the dial dialog open, before the fix: the dialog was open and modal, then the
whole view was removed from the document and put back. The `<dialog>` kept its `open` attribute
but was no longer modal (`:modal` false), so a tap on the calendar icon did nothing (`_open` returns
while `open` is set). The error from the review reproduces.

| Check (after the fix) | Result |
|---|---|
| View removed with the dialog open | The dialog is closed; the icon shows the dot for the moved block |
| View back, tap on the icon | The dialog opens modal and shows the moved block |
| ✕, Escape, tap next to the dialog | Closed, focus on the icon (1280 px). At 360 px the dialog fills the screen: no area next to it |
| `_open()` on a card that is not in the document | Returns without an error and without opening |
| Saving: blocks 08:00–12:00 and 12:00–18:00 against the plan 08:00–18:00 | The bar *Save*/*Discard* is gone right after saving |
| Saving, then only the phase of the sensor changes | The edited plan stays, *Save* stays; the bar goes when the saved plan arrives |
| Saving Monday, editing Tuesday, then the saved plan arrives | Tuesday and the bar stay, no hint of a change from outside |
| Normal saving | The bar goes when the saved plan arrives |

No error in the browser console in any of the runs.

### Check of today and the time line (ha-dev, HA 2026.12.0, change `add-today-in-schedule`)

On 2026-12-07 in headless Chrome (Playwright) against ha-dev, with the thermostat card for both
living room thermostats (linked) and the dial card for one of them. The time was set by overriding
`Date.now` in the browser; every service call was caught in the browser. Nothing was written to the
box.

| Check | Result |
|---|---|
| Monday 17:34 | Only *Mo* highlighted, its track has `aria-current="date"`, one band; label "17:34", `--now` 73.19 % |
| Line over the Monday block at 19:00 | The point under the line hits the block; a tap selects it, no draft |
| 17:35:58 → 17:36 | Label and line move with the next tick, the grid element is the same (not replaced) |
| Block with keyboard focus over a minute change | The same block keeps the focus |
| Drag over a minute change | Dragging goes on (label 17:41 during the drag), the draft is there after release |
| Sunday 23:59:58 → Monday | *So* → *Mo* without a reload, label 00:00 |
| Drag over midnight | *So* stays during the drag, *Mo* after release; the draft is kept |
| Clock one hour ahead, `visibilitychange` | The label shows the new time at once |
| Schedule off / empty schedule (states changed in the browser only) | Today and the line are shown |
| Dial card dialog on Tuesday 08:15 | *Di* highlighted, label 08:15; after closing, the tick calls `_placeNow` no more |
| 360 px, dark and light, 17:50 | Only the axis number 18 is hidden; no horizontal scrolling |
| 360 px, 00:05 | The label stays inside the card at the left edge, the axis number 0 is hidden |

No error of the cards in the browser console. The only caught service call was `system_log.write`
from the Home Assistant frontend itself (service workers were blocked in the test browser).

ha-dev now needs the image `stable`: its configuration was migrated by a newer Home Assistant, and
2026.10.2 refuses the storage file `http` (version 3).
