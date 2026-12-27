<img src="custom_components/fritzbox_thermostat_presets/brand/icon.png" alt="" width="96" align="right">

# Thermostat Presets for Fritzbox

[![Validate](https://github.com/tombrain/fritzbox-thermostat-presets/actions/workflows/validate.yml/badge.svg)](https://github.com/tombrain/fritzbox-thermostat-presets/actions/workflows/validate.yml)
[![Tests](https://github.com/tombrain/fritzbox-thermostat-presets/actions/workflows/tests.yml/badge.svg)](https://github.com/tombrain/fritzbox-thermostat-presets/actions/workflows/tests.yml)
[![GitHub Release](https://img.shields.io/github/v/release/tombrain/fritzbox-thermostat-presets)](https://github.com/tombrain/fritzbox-thermostat-presets/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![License: MIT](https://img.shields.io/github/license/tombrain/fritzbox-thermostat-presets)](LICENSE)

[![Open your Home Assistant instance and open this repository in the Marketplace (HACS).](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tombrain&repository=fritzbox-thermostat-presets&category=integration)

🇩🇪 [Deutsche Anleitung](README.de.md)

A Home Assistant custom integration to change the **comfort** and **eco (reduced)**
temperature** of FRITZ!DECT radiator thermostats connected to a Fritzbox.

The built-in AVM FRITZ!SmartHome integration can only change the current target temperature.
The comfort and eco temperatures used by the thermostat's schedule can only be changed in
the Fritzbox web UI. This integration makes them available as entities, so you can change them
from dashboards, scripts and automations.

> **Disclaimer:** This is an independent community project. It is not affiliated with,
> endorsed by or supported by AVM / FRITZ!. FRITZ!, FRITZ!Box and FRITZ!DECT are trademarks
> of their respective owners.

## Features

- Two entities per thermostat: **Comfort temperature** and **Eco temperature**
  (8–28 °C, 0.5 °C steps)
- Actions to **read and replace the weekly schedule** stored on the Fritzbox
- **Schedule** sensor (current phase, schedule, next change) and **Schedule active** switch
- **Holidays and absence** with actions, a **Holiday active** sensor and a **Holiday temperature**
  entity; ended holidays are cleaned up automatically
- **Thermostat card** for dashboards: edit the weekly schedule, temperatures and holidays per room;
  today and the current time are marked in the schedule
- **Thermostat dial card**: Home Assistant's thermostat card for FRITZ!SmartHome with a button that
  opens the weekly schedule of the room
- Uses the official, documented
  [FRITZ! Smart Home REST API](https://fritz.support/resources/SmarthomeRestApiFRITZOS82.html)
- Set up through the UI, no YAML required; thermostats paired later appear by themselves
- Local polling (every 60 seconds), no cloud
- Re-authentication when the password changes
- Diagnostics download for bug reports
- English and German translations

## Requirements

| | |
|---|---|
| Fritzbox | FRITZ!OS **8.20** or newer |
| Thermostats | FRITZ!DECT 301 (tested; the Fritzbox reports it as FRITZ!Smart Thermo 301), 302 and other thermostats exposed by the REST API should work |
| Home Assistant | 2025.3 or newer |
| Fritzbox user | rights **Smart Home** and **FRITZ!Box Einstellungen** (FRITZ!Box settings) |

### Create a Fritzbox user

1. Open the Fritzbox web UI (http://fritz.box).
2. Go to **System → FRITZ!Box Users → Add User**.
3. Choose a name (e.g. `homeassistant`) and a strong password.
4. Enable the rights **Smart Home** and **FRITZ!Box Einstellungen**.
   The second right is required by the REST API to *change* thermostat settings.
   Reading works with **Smart Home** alone.
5. Save.

## Installation

### Marketplace (recommended, Home Assistant 2026.11 or newer)

Since Home Assistant 2026.11, HACS is built in as the **Marketplace**.

1. Go to **Settings → Marketplace** and select **Add from link** in the upper-right corner.
2. Enter `https://github.com/tombrain/fritzbox-thermostat-presets` and select **Add**. If asked for the type, choose **Integration**.
   The first time, the Marketplace asks you to connect GitHub: it shows a code that you confirm
   on GitHub.
3. Open **Thermostat Presets for Fritzbox** and download it.
4. Restart Home Assistant.

Updates then appear as an update entity like for any other Marketplace repository.

### HACS (Home Assistant before 2026.11)

1. In HACS open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/tombrain/fritzbox-thermostat-presets` with type **Integration**.
3. Search for **Thermostat Presets for Fritzbox** and download it.
4. Restart Home Assistant.

### Manual

1. Copy the folder `custom_components/fritzbox_thermostat_presets` into the
   `custom_components` folder of your Home Assistant configuration.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration**.
2. Search for **Thermostat Presets for Fritzbox**.
3. Enter:
   - **Host**: `fritz.box` or the IP address of your Fritzbox
   - **Username** and **Password** of the Fritzbox user created above

Every thermostat appears as a device with two entities in the **Configuration** section.

## Usage

### Entities

| Entity | Description |
|---|---|
| `number.<thermostat>_comfort_temperature` | Comfort temperature (schedule "heating" periods) |
| `number.<thermostat>_eco_temperature` | Eco temperature (schedule "setback" periods) |
| `sensor.<thermostat>_schedule` | Current phase of the weekly schedule: `comfort`, `eco` or `off` |
| `switch.<thermostat>_schedule_active` | Switches the weekly schedule on or off |
| `binary_sensor.<thermostat>_holiday_active` | On while a holiday period of the Fritzbox is running |
| `number.<thermostat>_holiday_temperature` | Holiday temperature for all holiday periods |

The entity IDs depend on the thermostat name and the language of your Home Assistant at the
time of setup. With a German UI they are e.g. `number.living_room_komfort_temperatur`,
`sensor.living_room_zeitplan`, `switch.living_room_zeitplan_aktiv`,
`binary_sensor.living_room_urlaub_aktiv` and `number.living_room_urlaubstemperatur`.

A thermostat you pair while Home Assistant runs gets its device and entities with the next poll,
without a reload; the same applies if you delete its device and pair it again. Values you set on the
temperature entities are rounded to 0.5 °C.

### Dashboard card

```yaml
type: entities
title: Heating living room
entities:
  - entity: number.living_room_comfort_temperature
  - entity: number.living_room_eco_temperature
```

### Thermostat card

> 📖 **[Guide with screenshots](docs/cards.md)**: both cards, use with FRITZ!SmartHome and groups of thermostats.

The integration ships its own dashboard card. It shows the weekly schedule, the temperatures and the
holidays of one room at a time and writes through the actions and entities of the integration.
No resource entry and no separate download in the Marketplace or HACS are needed: after installing the integration and
restarting Home Assistant, add the card in the dashboard editor (**Add card → FRITZ!DECT
Thermostat**) or with YAML:

```yaml
type: custom:fritz-thermostat-card
entities:                      # schedule sensors; leave out for all thermostats
  - sensor.living_room_schedule
  - sensor.office_schedule
```

![Thermostat card](assets/card.png)

- **Status:** current phase and next change; tap **Schedule active** to switch the schedule on or
  off, the **Holiday** chip opens the holiday tab.
- **Temperatures:** comfort, eco and holiday temperature; a new value is sent when you leave the
  field or press Enter.
- **Schedule:** drag a comfort block to move it, drag its edges to change start or end (15-minute
  steps). Double-click a free spot or use **+** to add a block of one hour, **⧉** copies a day to
  other days. A selected block shows its start and end as fields and can be deleted. With the
  keyboard: arrow keys move the focused block, Shift + arrow keys change its end, Delete removes it.
  The card checks the rules of the Fritzbox while you edit (15-minute grid, no overlaps, at most
  4 switches per day and kind, at least one comfort block) and only then allows **Save**. Save can
  also write the same plan to other rooms of the card.
- **Holiday:** list of the planned periods with **Remove**, **Away now until …** (or **End
  absence** while a holiday runs) and a form to plan a holiday with start and end (date and full
  hour) and an optional temperature. Both can be applied to all rooms of the card.
- **Linked rooms:** with `linked: true` the card treats all its rooms as one, for example the two
  thermostats of one room. It shows the plan and values of the first room, under the title
  `title` (default: the room names), and every change goes to all rooms: the plan, comfort and eco
  temperature, the schedule switch, holidays and absence. If the rooms differ, a notice says in
  what.

```yaml
type: custom:fritz-thermostat-card
title: Bathroom
linked: true
entities:
  - sensor.bathroom_left_schedule
  - sensor.bathroom_right_schedule
```

The card follows the language of your user profile (German or English) and the time zone of
Home Assistant, and works in light and dark themes and on phones.

### Thermostat dial card

> 📖 **[Guide with screenshots](docs/cards.md)**: both cards, use with FRITZ!SmartHome and groups of thermostats.

If you also use the AVM integration **FRITZ!SmartHome** (`fritzbox`, part of Home Assistant), a
second card combines its round thermostat card with the weekly schedule. It shows Home Assistant's
own thermostat card for a climate entity of FRITZ!SmartHome, unchanged, with a small calendar
button in the upper left corner. The button opens the thermostat card described above for exactly
this thermostat in a dialog: weekly schedule, temperatures and holidays.

```yaml
type: custom:fritz-thermostat-dial
entity: climate.office                     # climate entity of FRITZ!SmartHome
schedule_entity: sensor.office_schedule    # optional, see below
name: Office                               # optional; other options go to the thermostat card
```

![Thermostat dial card](assets/dial.png)

- **Requirement:** the climate entity comes from FRITZ!SmartHome. Without it the card only shows a
  notice; this integration does not need FRITZ!SmartHome, use `custom:fritz-thermostat-card`
  instead.
- **Finding the schedule:** without `schedule_entity` the card looks for the schedule sensor of the
  same thermostat by its AIN (FRITZ!SmartHome uses the AIN as the unique ID of the climate entity),
  then by the same device name. If nothing or more than one sensor fits, the button is disabled and
  says so; set `schedule_entity` then.
- **Groups:** `entity` can also be a climate group of FRITZ!SmartHome thermostats, for example
  from [Climate Group Helper](https://github.com/bjrnptrsn/climate_group_helper). The card reads the
  members from the attribute `entity_id` or `member_entities` (Climate Group Helper) and finds the schedule of each one. The dialog then shows
  one plan for all members (`linked: true`, see above): saving writes it to every member. If a
  member has no schedule sensor, the button is disabled; `schedule_entity` also takes a list.
  Keep the members' plans equal; a group that mirrors changes between its members otherwise sees
  different switching times.
- **Dialog:** close it with ✕, Escape or a tap next to it; on phones it fills the screen. Unsaved
  changes to the plan are kept while the page stays open, and the button shows a dot.
- All keys except `entity` and `schedule_entity` (for example `name`, `show_current_as_primary`,
  `features`) are passed on to the thermostat card. Add the card in the dashboard editor
  (**Add card → FRITZ!DECT Thermostat (dial)**); its visual editor offers the three fields, with
  the climate entities of FRITZ!SmartHome and groups of them.

### Action

```yaml
action: number.set_value
target:
  entity_id: number.living_room_comfort_temperature
data:
  value: 21.5
```

### Automation example: warmer comfort temperature on cold days

```yaml
automation:
  - alias: "Raise comfort temperature when it's freezing"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.outdoor_temperature
        below: 0
    actions:
      - action: number.set_value
        target:
          entity_id: number.living_room_comfort_temperature
        data:
          value: 22.5

  - alias: "Normal comfort temperature"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.outdoor_temperature
        above: 3
    actions:
      - action: number.set_value
        target:
          entity_id: number.living_room_comfort_temperature
        data:
          value: 21.5
```

### Weekly schedule

The weekly schedule of a thermostat is stored on the Fritzbox and keeps running when
Home Assistant is off. Two actions read and replace it. As target you can use a thermostat
device, an area or any entity of the thermostat (e.g. its comfort temperature).

A schedule lists the **comfort windows** per weekday; the rest of the week uses the eco
temperature:

```yaml
action: fritzbox_thermostat_presets.get_schedule
target:
  entity_id: number.living_room_comfort_temperature
response_variable: plan
```

```yaml
# Response
thermostats:
  <device_id>:
    name: Living room
    enabled: true          # false if the schedule is switched off in the Fritzbox
    schedule:
      monday: ["06:00-08:00", "17:00-22:00"]
      tuesday: ["06:00-08:00", "17:00-22:00"]
      wednesday: ["06:00-08:00", "17:00-22:00"]
      thursday: ["06:00-08:00", "17:00-22:00"]
      friday: ["06:00-08:00", "15:00-23:00"]
      saturday: ["08:00-23:00"]
      sunday: ["08:00-22:00"]
```

`set_schedule` replaces the complete schedule of every target and switches the schedule on:

```yaml
action: fritzbox_thermostat_presets.set_schedule
target:
  area_id: living_room
data:
  schedule:
    monday: ["06:00-08:00", "17:00-22:00"]
    tuesday: ["06:00-08:00", "17:00-22:00"]
    wednesday: ["06:00-08:00", "17:00-22:00"]
    thursday: ["06:00-08:00", "17:00-22:00"]
    friday: ["06:00-08:00", "22:00-01:00"]   # until 01:00 on Saturday
    saturday: ["08:00-23:00"]
    sunday: []                               # eco all day
response_variable: backup
```

Rules (checked before anything is sent to the Fritzbox):

- All seven weekdays are required; an empty list means eco all day.
- Times in 15-minute steps, format `HH:MM-HH:MM`, `24:00` is allowed as end.
- A window that ends before it starts continues into the next day (Sunday into Monday).
- Windows must not overlap; touching windows are joined.
- At most 4 changes to comfort and 4 changes to eco per day.
- At least one comfort window per week.

When reading, windows are split at midnight (`22:00-24:00` on one day, `00:00-01:00` on the
next). The output of `get_schedule` can be passed to `set_schedule` unchanged, e.g. to copy a
schedule to another thermostat.

The previous schedule is returned as `previous.<device_id>` and written to the log, so you can
restore it by passing `backup.previous.<device_id>.schedule` to `set_schedule` again.
Comfort and eco temperatures are not changed by these actions.

If one of several thermostats fails, the others are still read or written. `get_schedule` then
lists the failed ones under `failed.<device_id>` (`name`, `error`). `set_schedule` does the same when
you ask for a response and at least one schedule was written, so that `previous` is not lost.
**Check `backup.failed` in that case:** the action does not stop your automation. Without a response
it fails with a message naming the thermostats.
A thermostat you name as device or entity that the Fritzbox does not report counts as failed; one that
is only part of a targeted area or label is skipped and logged.

If writing failed, for example with a timeout, the Fritzbox may have applied the new schedule anyway.
The old one is then in `failed.<device_id>.previous`, and as a warning in the log.

#### Schedule sensor and switch

`sensor.<thermostat>_schedule` shows which phase the schedule plans right now:

| State | Meaning |
|---|---|
| `comfort` | Inside a comfort window |
| `eco` | Outside the comfort windows |
| `off` | The schedule is switched off (manual control at the thermostat) |

| Attribute | Content |
|---|---|
| `schedule` | Comfort windows per weekday, same format as `get_schedule`; also shown while the schedule is off, as long as the Fritzbox keeps it |
| `next_change` | Time of the next change, with time zone; empty when the schedule is off or always comfort |
| `next_phase` | Phase after `next_change`: `comfort` or `eco` |
| `fritzbox_group` | Name of the Fritzbox group the thermostat belongs to, empty without a group (see [Fritzbox groups](#fritzbox-groups)) |

The sensor changes its state at the switch times on its own; it does not wait for the next poll
of the Fritzbox. The schedule is read every 10 minutes and right after `set_schedule`.

`switch.<thermostat>_schedule_active` is on while the Fritzbox runs the weekly schedule
(`timerMode: weekly`). Switching it off sets the timer to `disabled`: the thermostat keeps its
current temperature until you change it at the device. Comfort and eco temperatures, holidays
and the summer period stay as they are.

Home Assistant remembers the last valid schedule it read for every thermostat, also across
restarts. When switching on, it sends the schedule the Fritzbox still has; if the Fritzbox
dropped it while the schedule was off, the remembered one is written back. If neither is known,
you get an error and should set a schedule with `set_schedule`. The remembered schedules are
part of the diagnostics and are deleted when you remove the integration.

Limits:

- The sensor shows the phase **according to the schedule**, not the actual state of the
  thermostat. Holidays, the summer period, a manual change at the device, an open window or
  boost are not taken into account.
- The phase is calculated in the time zone of Home Assistant. It must be the same as the time
  zone of the Fritzbox.

### Holidays and absence

The Fritzbox stores up to 4 holiday periods per thermostat and runs them on its own, also when
Home Assistant is down: during a holiday the thermostat holds the holiday temperature instead of
the weekly schedule. Four actions change these periods; like the schedule actions they take
devices, areas or entities as target and change every thermostat on its own.

| Action | What it does |
|---|---|
| `set_holiday` | Adds a period from `start` to `end`, optionally with `temperature` |
| `start_absence` | Holiday from the current full hour `until` a time or date; if a holiday is already running, its end is moved instead |
| `end_absence` | Removes the running period, e.g. when you come back early; other periods stay |
| `clear_holidays` | Deletes all periods, only those starting on the date `start`, or with a time (`2027-02-10 08:00:00`) only the one starting exactly then |

Start and end are full hours. A date without time means until the end of that day, so
`end: "2027-01-03"` lasts until 4 January 00:00.

```yaml
# Everybody leaves for the holidays: absent until the end of 28 December
action: fritzbox_thermostat_presets.start_absence
target:
  area_id: apartment
data:
  until: "2026-12-28"
  temperature: 16
```

```yaml
# Back home early
action: fritzbox_thermostat_presets.end_absence
target:
  area_id: apartment
```

```yaml
action: fritzbox_thermostat_presets.set_holiday
target:
  entity_id: number.living_room_comfort_temperature
data:
  start: "2026-12-20 08:00:00"
  end: "2027-01-03"
```

**Holiday temperature:** the Fritzbox has one holiday temperature per thermostat for all its
periods. `temperature` sets it; without it the temperature stored on the Fritzbox is kept. The
Fritzbox forgets the temperature once a thermostat has no periods left, so Home Assistant
remembers the last one and uses it for the next holiday. The very first holiday of a thermostat
needs a temperature.

**Checks before sending:** the actions refuse, without writing anything, a fifth period,
overlapping periods, a period overlapping an enabled summer period of the thermostat, start or
end not on the full hour, an end that is not in the future, periods of a year or longer or
ending more than a year ahead, and temperatures outside 8–28 °C or not in 0.5 °C steps. If
one of several targets breaks a rule, no thermostat is changed. The previous periods are written
to the log.

**Thermostats that cannot be reached:** a thermostat you name as device or entity that the Fritzbox
does not report makes the action fail with its name, after the others were changed. One that only
belongs to a targeted area or label is skipped and logged.

**Ended periods are deleted:** the Fritzbox stores holidays without a year and does not delete
them after they end, so last year's Christmas holiday would apply again. Home Assistant
therefore remembers which year each period belongs to and deletes ended periods from the
Fritzbox with the next poll (every 10 minutes), also after a restart. A period it sees for the
first time is taken as running or upcoming: a holiday that was entered in the Fritzbox user
interface and already ended while Home Assistant was off is taken as next year's and stays until
you delete it with `clear_holidays`.

`binary_sensor.<thermostat>_holiday_active` is on while the Fritzbox reports a running holiday
(`isHolidayActive`, polled every 60 seconds). Its attributes:

| Attribute | Content |
|---|---|
| `periods` | Holiday periods of the thermostat sorted by start, each with `start` and `end` (time with time zone and the year Home Assistant assigned); `null` while the thermostat cannot be read |
| `temperature` | Holiday temperature stored on the Fritzbox, empty without periods or while the thermostat cannot be read |

`number.<thermostat>_holiday_temperature` shows the holiday temperature of the Fritzbox, or the
remembered one when the thermostat has no periods. Setting it changes the temperature of all
periods; without periods nothing is sent and the value is used for the next holiday.

Changing holidays needs the right **FRITZ!Box Einstellungen** (FRITZ!Box settings), like the
schedule. Times are converted in the time zone of Home Assistant, which must be the same as the
time zone of the Fritzbox.

### Fritzbox groups

Thermostat groups of the Fritzbox do **not** become devices in Home Assistant; devices that
older versions created for groups are removed when the integration starts. Every thermostat
in a group stays a device of its own with all its entities, and actions and the switch only
read and write the timer of that thermostat.

The Fritzbox keeps a separate timer for a group and for each member, and the thermostat runs
its own. The Fritzbox user interface, however, shows and edits the plan of the **group**: after
`set_schedule` on a member it still shows the old plan, and saving the group there probably
writes the group's plan back to the members. The sensor attribute `fritzbox_group` tells you
that a thermostat is in a group. If you manage schedules in Home Assistant, it is easiest to
delete the groups in the Fritzbox and use areas instead: an action with an area as target
writes all thermostats in it:

```yaml
action: fritzbox_thermostat_presets.set_schedule
target:
  area_id: living_room
data:
  schedule:
    monday: ["06:00-08:00", "17:00-22:00"]
    tuesday: ["06:00-08:00", "17:00-22:00"]
    wednesday: ["06:00-08:00", "17:00-22:00"]
    thursday: ["06:00-08:00", "17:00-22:00"]
    friday: ["06:00-08:00", "17:00-23:00"]
    saturday: ["08:00-23:00"]
    sunday: ["08:00-22:00"]
```

A device the Fritzbox no longer reports (a deleted thermostat or group) stays unavailable and
can be removed with **Delete** on its device page.

## Troubleshooting

| Problem | Solution |
|---|---|
| *Invalid authentication or missing user rights* during setup | Check username and password. Make sure the user has the **Smart Home** right. |
| *Failed to connect* | Check the host. Try the IP address instead of `fritz.box`. Make sure FRITZ!OS is 8.20 or newer (older versions don't have the REST API). |
| *Access denied … needs the right 'FRITZ!Box settings'* when changing a value | Give the Fritzbox user the right **FRITZ!Box Einstellungen**. |
| *The FRITZ!Box rejected the user name or password* | The password or user changed. Log in again in the integration (**Settings → Devices & services**, the integration asks to authenticate again). |
| *The Fritzbox accepts no logins for a while after failed attempts* | The Fritzbox blocks logins after wrong passwords, also from other devices. Wait a moment and try again. |
| An action reports a thermostat as *not available* | The Fritzbox no longer reports it, or it belongs to a second Fritzbox whose entry is not loaded. Check the thermostat in the Fritzbox, or delete its device if it is gone. |
| Changing a value fails | If a **temperature limit** (*Temperaturgrenze*) is set for the thermostat in the Fritzbox, values outside this range may be rejected. |
| Value is shown in Home Assistant but the thermostat display hasn't changed yet | The Fritzbox sends the new value with the next radio contact of the thermostat, which can take a few minutes. |
| Thermostat shows up twice | This integration creates its own devices, separate from the built-in AVM FRITZ!SmartHome integration. |

### When the Fritzbox does not answer

Short outages (a restart of the Fritzbox, a firmware update, a lost connection) are not visible: the
entities keep their last values. They become **unavailable** if the Fritzbox has not answered
for more than 10 minutes (comfort and eco temperature, *Holiday active*) or 25 minutes (schedule,
*Schedule active*, holiday temperature, per thermostat), so that automations do not rely on old
values. They come back with the first answer of the Fritzbox. The log has one warning at the start
of an outage and one message at its end. Requests to the Fritzbox are sent one after another, so
a session that expired is renewed once.

**Login block:** after wrong passwords the Fritzbox allows no login for a while (`BlockTime`). The
integration does not try during that time and treats it like a short outage; it logs in by itself
afterwards. Credentials the Fritzbox has rejected are not sent again: Home Assistant asks you for
new ones.

### Debug logging

```yaml
logger:
  default: warning
  logs:
    custom_components.fritzbox_thermostat_presets: debug
```

### Diagnostics

**Settings → Devices & services → Thermostat Presets for Fritzbox → ⋮ → Download diagnostics.**
Username and password are removed, as are the push mail settings of the devices. Please attach this
file to bug reports.

## Development

### Probe script

A standalone script (Python standard library only) to test the Fritzbox API without
Home Assistant:

```bash
python tools/fritz_probe.py --user <user>                                # list thermostats
python tools/fritz_probe.py --user <user> --get "<UID>"                  # full unit config as JSON
python tools/fritz_probe.py --user <user> --uid "<UID>" --comfort 21.5   # set
```

### Local Home Assistant

```bash
cd ha-dev
docker compose up -d
```

Home Assistant runs at http://localhost:8123 and loads the integration from
`custom_components/`. Run `docker compose restart` after code changes.

Set up against a real Fritzbox, this instance reads and **writes real thermostats**. To try changes
that write, block the service calls in the browser or use a simulated box, as described in
[docs/fritzbox-timer-notes.md](docs/fritzbox-timer-notes.md#test-against-a-simulated-box).

### Tests

```bash
pip install -r requirements_test.txt
pytest
node --test 'tests/frontend/*.test.mjs'   # logic of the card, Node 22 or newer
```

Or without a local Python, in Docker:

```bash
docker run --rm -v "$PWD:/repo" -w /repo python:3.14-slim \
  sh -c "pip install -q -r requirements_test.txt && pytest"
```

## Fork and development

This repository is a fork of
[tombrain/fritzbox-thermostat-presets](https://github.com/tombrain/fritzbox-thermostat-presets).
It extends the integration with the thermostat's **weekly schedule** (read and write), its
**holiday periods** and a dashboard card. The domain `fritzbox_thermostat_presets` is kept
so the changes can be offered upstream; installing this fork replaces the original integration.

Upstream changes are merged with:

```bash
git fetch upstream
git merge upstream/main
```

### Releases

1. A change is merged into `main` through a pull request, with its entry under *Unreleased* in
   `CHANGELOG.md`; the OpenSpec change is archived.
2. A release pull request sets `version` in
   `custom_components/fritzbox_thermostat_presets/manifest.json` and dates the CHANGELOG section.
3. A GitHub release `vX.Y.Z` on `main` with that section as text. The workflow
   `release.yml` then attaches `fritzbox_thermostat_presets.zip`, which HACS installs.

Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec): proposals,
specs, designs and tasks live in `openspec/changes/<name>/`, accepted specs in
`openspec/specs/`. Node, OpenSpec and Python are pinned in `.mise.toml`
(`mise install`); Renovate keeps dependencies up to date.

## License

[MIT](LICENSE)
