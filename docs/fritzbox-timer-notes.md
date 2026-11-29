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

## Holiday periods (for the holiday change)

| Topic | Finding | Source |
|---|---|---|
| Schema | `interfaces.thermostatInterface.holidayPeriods = {temperature: {mode, celsius}, periods: [{startTime, endTime, deleteAfterEndActive}]}`, at most 4 periods, one shared temperature (8–28 °C, 0.5 steps). | Spec |
| Time | Minutes since 1 January 00:00 without year; 29 February is always counted. Multiple of 60, maximum 526980 (31 Dec 23:00). `endTime` only sets the day: the period lasts until the end of that day. `startTime > endTime` spans New Year. | Spec |
| Changes | Only by writing the whole `periods` list. `periods: []` clears all and works without a temperature. A `PUT` without a stored temperature fails with code 1009. | Spec, Others |
| Overlap | Periods must not overlap each other or an enabled `summerPeriod`; the box also rejects periods touching the summer period. | Spec, Others |
| `deleteAfterEndActive` | "TO BE DONE, NOT FUNCTIONAL". | Spec |
| Recurrence | Not documented for holidays (only the summer period repeats every year). | – |
| Device lock | The device is locked during a holiday. | Others (AHA documentation) |
| Status | `isHolidayActive` and `isSummertimeActive` are read-only in `overview/units` and the configuration. | Spec |

## Other

- Writing needs the right *FRITZ!Box Einstellungen* (`/configuration` requires `boxadmin` or
  `apps`). Rate limits are not documented.
- With `isConnected: false` the box may return last known or default values. Whether a `PUT`
  succeeds while the thermostat is out of reach is not documented.
- A `GET` right after a `PUT` shows the new timer (own box, thermostat connected).

### Known spec errors

- `summerPeriod`: "525600 → 31st December 23:00" is wrong; 525600 is 31 December 00:00.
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

### Real test of hiding groups (ha-dev, HA 2026.10.2, change `hide-fritzbox-groups`)

The groups had already been deleted on the box (see [Groups](#groups)), so the old group devices
were no longer reported: they stayed unavailable after the update and could be removed with
*Delete device*; deleting a reported thermostat was refused by the integration. The four
thermostats kept their entities, `fritzbox_group` was empty for all of them. The automatic
removal of devices of groups the box still reports is covered by the unit tests only.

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
