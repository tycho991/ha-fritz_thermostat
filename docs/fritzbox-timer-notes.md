# FRITZ!Box timer and holiday notes

Notes on how the FRITZ! Smart Home REST API handles the weekly timer and holiday periods of
FRITZ!DECT radiator thermostats. Every finding names its source:

- **Spec**: official OpenAPI file for FRITZ!OS 8.20 (API 0.9.5). The 8.50 file (API 1.0.0)
  has the same timer and holiday schemas.
- **Others**: behaviour other projects report from real boxes (see [Sources](#sources)).
- **Own box**: checked against our own FRITZ!Box and FRITZ!DECT 301. *Still open*, see
  [Checks on the own box](#checks-on-the-own-box).

## Weekly timer

| Topic | Finding | Source |
|---|---|---|
| Location | `timer` is a top-level property of `configuration/units/{UID}`. Comfort/eco temperatures, `holidayPeriods` and `summerPeriod` live in `interfaces.thermostatInterface`. | Spec |
| Partial `PUT` | The spec does not say whether a `PUT` merges or replaces. Several clients send single-field bodies (only `timer`, only `comfortTemperature`, only `holidayPeriods`) without reported side effects. No one has reported testing `timer` alone against the other fields. | Others (FRITZ!OS 8.21, 8.25) |
| `timerMode` | For thermostats only `disabled` and `weekly`. `disabled` gives full manual control. | Spec |
| `disabled` keeps the list? | Not documented. A remark on *templates* ("do not allow keeping the configuration of the last used timer") suggests units do keep it. | Spec (inference) |
| Entry | `{time, temperaturePreset}`, `time` = minutes since Monday 00:00, 0–10079, multiple of 15, no duplicates. `temperaturePreset`: `comfort`, `reduced` (`unknown` in the enum). | Spec |
| Count | Up to 4 comfort and 4 reduced switches per weekday, at most 56 entries. Even number of entries, except exactly one `comfort` entry at time 0 (always comfort). | Spec |
| Order | A switch must differ from the previous one (alternating presets). Sorting and wrap-around at the end of the week are not mentioned. | Spec |
| Always reduced | A single `reduced` entry is explicitly not allowed. An empty list is not documented. | Spec |
| Daylight saving time | Handled by the box. | Spec |

## Errors

| Topic | Finding | Source |
|---|---|---|
| Body | `{"errors": [{"code", "field", "message", "extension"}]}`; `field` uses `->` as path separator, e.g. `holidayPeriods->temperature`. | Spec, Others |
| Codes | 1000–1009 value errors (1009 missing data), 2001 UID not found, 2004 item not valid, 2007 item conflict, 3001 no permission, 3005 not supported, 3006 busy, 4000 internal error. | Spec |
| HTTP status | Not documented. An expired SID and missing rights both come back as **HTTP 400 with code 3001**, not as 401/403. | Others (FRITZ!OS 8.25) |

The integration therefore treats HTTP 400 with code 3001 like 401/403: it logs in again once and
then reports missing rights. Error messages show `message (field)` instead of the raw body.

## Groups

| Topic | Finding | Source |
|---|---|---|
| Representation | A group has its own unit (`isGroupUnit: true`, unit type `thermostatGroup`) with its own `timer` and `thermostatInterface` incl. `holidayPeriods`. Members carry `groupUid`. | Spec |
| Writing a member | "Controlling a thermostat that is part of a group via its individual interface in the unit will overwrite the status of all thermostat-members in a group." Whether this applies to the member's timer is not documented. | Spec |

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
- Whether a `GET` right after a `PUT` shows the new timer, or only after the next radio contact,
  is not documented.

### Known spec errors

- `summerPeriod`: "525600 → 31st December 23:00" is wrong; 525600 is 31 December 00:00.
- 8.20 schema field `isAdaptiveRunning` vs. `isAdaptiveActive` in the examples (renamed in 8.50).
- No HTTP status codes are documented (see [Errors](#errors)).

## Checks on the own box

To be done with `tools/fritz_probe.py` (tasks 2.1–2.3), results go into this file:

- FRITZ!OS version and thermostat firmware
- `PUT` with only `timer` leaves comfort/eco, holiday and summer period unchanged
- `timerMode: disabled` without `weekly`: accepted? Is the list still there afterwards?
- Empty `weekly` list: accepted or rejected (error code)?
- Error body for an invalid entry (e.g. `time: 7`)
- Invalid SID: HTTP status and error code, e.g.
  `curl -s -w ' HTTP %{http_code}\n' -H 'Authorization: AVM-SID 0000000000000000' http://fritz.box/api/v0/smarthome/overview/units`
- `GET` right after `PUT`: new timer visible immediately?
- Is the 301 in a group (`groupUid`)?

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
