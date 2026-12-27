# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.7.6] - 2026-12-27

### Fixed

- A linked card named a later holiday as the next one although another room could not be read.
- A thermostat that could not be read counted as set differently in a linked card.

## [0.7.5] - 2026-12-27

### Fixed

- In a linked card, *Start absence* could cut short a holiday running in one of the rooms. It applies
  to the other rooms only then.
- *Remove* also deleted a holiday of another linked room that started at the same time but ended
  differently.
- With different ends the holiday chip named the earlier one.
- The temperature hint of the holiday form could say "optional" while the field was required.

## [0.7.4] - 2026-12-27

### Fixed

- Linked thermostats showed only the holidays of the first one: a holiday of another one was
  invisible and could not be removed. Holidays of all linked rooms are listed now, with the room
  names where they differ, and the holiday temperature is part of the difference notice.

## [0.7.3] - 2026-12-27

### Fixed

- On phones the header of the dial card's schedule dialog was covered by the status bar, so the close
  button was hard to hit.
- The hint of the holiday form showed the temperature with a point in every language.

## [0.7.2] - 2026-12-27

### Added

- Thermostats paired while Home Assistant runs get their device and entities without a reload.

### Changed

- Actions report a thermostat you name that cannot be reached as failed instead of skipping it
  silently. Comfort and eco temperatures are rounded to 0.5 °C.
- `set_schedule` also returns the old schedule of a thermostat whose write failed, as
  `failed.<device_id>.previous`, and logs the old schedules as a warning then. After a timeout the
  FRITZ!Box may have applied the new schedule anyway.
- The holiday temperature is rounded to 0.5 °C. Values in between made later holiday actions fail.

### Fixed

- After a password change the integration kept logging in with the old password, which could keep the
  login block of the FRITZ!Box active. Rejected credentials are no longer sent again.
- A temporary login block of the FRITZ!Box was treated as wrong credentials and stopped the updates
  until you logged in again. It now counts as a short outage, and the login form names it.
- Errors with HTTP 5xx put the whole answer of the FRITZ!Box into the message.
- The thermostat card stopped updating after typing a temperature and then pressing a block.
- The dial card kept its mark for unsaved changes when the dialog was closed while saving.
- The calendar icon of the dial card stayed disabled after a single connection error while loading.
- The holiday form required a temperature while the thermostat could not be read.
- Dragging a block while a new schedule arrived could change the wrong block or break the card; a
  block removed during the drag stopped the card from updating.
- After a failed write Home Assistant showed the old state until the next poll, although the
  FRITZ!Box may have applied the change.
- A wrong password was reported as a missing user right.
- Deleting a device or downloading diagnostics failed while the integration was not loaded.
- The card showed error keys instead of texts after a single failed request, and a timeout during
  login gave no reason.
- With older Home Assistant versions, overlapping polls could bring back an outdated schedule.

## [0.7.1] - 2026-12-26

### Changed

- `set_schedule` with a response no longer fails when only some thermostats could not be written: it
  returns `previous` for the written ones and `failed` for the others, so the backup is not lost.
  `get_schedule` returns the readable thermostats and lists the others under `failed`.

### Fixed

- In a sections view the dial card grew over the card below after the first tap, so that its buttons
  could not be used.
- Switching the weekly schedule on or off while `set_schedule` runs could write the old plan back.
- A broken entry in the timer of the FRITZ!Box stopped the schedule sensor and `get_schedule`.
- The holiday temperature could keep showing its old value after the periods had been deleted in the
  FRITZ!Box user interface.
- The holiday sensor showed outdated periods of a thermostat that could not be read for more than
  25 minutes. `periods` is now empty (`null`) then, and the card says "Not available".
- A rejected comfort or eco temperature put the whole answer of the FRITZ!Box into the message.
- Old devices of Fritzbox groups are removed even if the AIN of a group differs from its UID.

## [0.7.0] - 2026-12-07

### Added

- The weekly schedule of the thermostat card highlights today's row and shows the current time as a
  line, strong on today and faint on the other days, with the time above the grid. The line moves
  every minute. Day and time follow the time zone of Home Assistant. The same applies in the schedule
  dialog of the dial card. Tapping and dragging blocks under the line works as before.

## [0.6.0] - 2026-12-03

### Fixed

- The dial card closes its dialog when you leave the view with the dialog open (for example with the
  back button). Before, the calendar icon did nothing after you came back. Unsaved changes are kept,
  as when closing the dialog yourself.
- The thermostat card no longer shows *Save* and *Discard* for good after saving when the Fritzbox
  joins touching blocks (08:00–12:00 and 12:00–18:00 become 08:00–18:00). Changes you make after
  saving are kept when the saved plan arrives, and a change of phase or a short outage of the sensor
  is no longer taken for the arrival of the saved plan.
- The comfort and eco temperature show the new value as soon as the action returns, also when you
  change both within a few seconds. Before, the second change could show the old value for up to ten
  seconds.
- The actions (`set_schedule`, `get_schedule` and the holiday actions) no longer fail with an error when
  the area, label or device you target also contains a device of another integration whose identifier
  does not have two parts.
- The manufacturer on the device page stays the one the Fritzbox reports, also after a restart.
  Before, it fell back to "AVM" each time the integration was set up.
- Writing (`set_schedule`, the schedule switch, holiday actions, temperatures) no longer waits for the
  device list of the Fritzbox. Model and firmware are read on their own every 10 minutes.
- The README and the bug report form say that the Fritzbox reports the FRITZ!DECT 301 as
  FRITZ!Smart Thermo 301.
- After the session on the Fritzbox expired, requests that ran at the same time could log each other
  out, so Home Assistant asked for new credentials although the password was right. Requests to the
  Fritzbox now run one after another; an expired session is renewed once.
- A response of the Fritzbox that is not readable (a web page instead of JSON, an empty or broken
  answer, a broken login challenge) counts as a connection problem. It no longer aborts the whole
  poll or an action: the other thermostats are read and written, and the message names the thermostat.
  Setup shows *Failed to connect* instead of *Unexpected error*.
- A holiday that ends more than a year ahead is refused, also if it starts less than a year ahead
  (for example 1–10 December of next year, set on 2 December). The Fritzbox stores holidays without
  a year and would have run it at once this year. The message now names the end. **Holidays created
  this way with an earlier version stay on the Fritzbox:** the binary sensor *Holiday active* is on
  although the period only begins next year. Delete the period with `clear_holidays` (or on the
  Fritzbox) and set it again later.
- *Remove* in the thermostat card deletes only the period you confirmed. Before, it also deleted
  every other period that started on the same day.
- Ended holiday periods no longer block new ones: they do not count towards the limit of four
  periods or for overlaps, and the write drops them. Setting the same days again for next year
  works right after the old period ended.

### Changed

- While the Fritzbox does not answer, the entities show their last values only for a while: comfort
  and eco temperature and *Holiday active* for 10 minutes, schedule, *Schedule active* and holiday
  temperature for 25 minutes (per thermostat). After that they are **unavailable** until the Fritzbox
  answers again. Before, they showed the old values without limit. Automations that relied on the
  frozen value now see `unavailable`.
- An outage is logged once as a warning, with a message when it ends, instead of a warning with every
  poll.
- `clear_holidays` takes a `start` with a time (`2027-02-10 08:00:00`) and then deletes only the
  period starting exactly then. A date alone works as before and deletes all periods starting that day.

## [0.5.2] - 2026-12-01

### Fixed

- The device page shows the model, model ID and firmware of every thermostat (for example
  "FRITZ!Smart Thermo 301 (0x60007)", firmware "05.34") instead of an unknown model. The values are
  read from the Fritzbox every 10 minutes with the schedules, so a firmware update shows up there too.
  The Fritzbox reports the FRITZ!DECT 301 under its new product name FRITZ!Smart Thermo 301.
- The diagnostics contain the devices of the Fritzbox, without their push mail settings.

## [0.5.1] - 2026-11-30

### Fixed

- Device names no longer keep the spaces before or after the name that the Fritzbox stores when they
  were typed in its UI. A blank name falls back to the UID. Entity IDs do not change.

## [0.5.0] - 2026-11-30

### Added

- Thermostat dial card `custom:fritz-thermostat-dial`, shipped and loaded like the thermostat card.
  It shows Home Assistant's own thermostat card for a climate entity of the AVM integration
  FRITZ!SmartHome, with a small calendar button in the upper left corner that opens the weekly
  schedule, temperatures and holidays of the same thermostat in a dialog.
- The dial card finds the schedule sensor by the AIN of the climate entity, then by the device name;
  `schedule_entity` sets it explicitly. Unsaved changes in the dialog are kept until the page is
  closed and marked on the button.
- Without FRITZ!SmartHome the dial card shows a notice that points to `custom:fritz-thermostat-card`;
  the integration itself does not need FRITZ!SmartHome.
- Visual editor for the dial card (climate entity, schedule sensor, name).
- The dial card also takes a climate group of FRITZ!SmartHome thermostats (members in the
  attribute `entity_id` or `member_entities`, for example from Climate Group Helper). It finds the schedule of every
  member, and the dialog edits one plan for all of them. `schedule_entity` also takes a list.
- Option `linked: true` (with `title`) for the thermostat card: all rooms of the card are edited as
  one, and the plan, temperatures, schedule switch, holidays and absence are written to all of them.
  A notice shows when the rooms differ.

### Fixed

- Both cards load `model.js` with their own version (`?v=`). Before, a browser or the companion
  app could keep an older cached `model.js` after an update and pair it with the newer card.

## [0.4.0] - 2026-11-29

### Added

- Thermostat card `custom:fritz-thermostat-card`, shipped with the integration and loaded in every
  dashboard automatically (no resource entry, no separate HACS download). Per room it shows the
  current phase, the chips "Schedule active" (tap to switch) and "Holiday", and fields for the
  comfort, eco and holiday temperature.
- Weekly schedule in the card: drag and resize comfort blocks in 15-minute steps, add blocks by
  double click or "+", copy a day to other days, edit by keyboard; the REST API rules are checked
  while editing, *Save* calls `set_schedule` and can write the same plan to other rooms.
- Holidays in the card: list of the periods with *Remove*, *Away now until …* / *End absence* and
  a form to plan a holiday, optionally for all rooms of the card.
- Visual card editor to choose the thermostats; German and English texts, light and dark theme,
  phone width.

## [0.3.0] - 2026-11-29

### Added

- Actions `set_holiday`, `start_absence`, `end_absence` and `clear_holidays`: add, start, extend,
  end and delete the holiday periods stored on the Fritzbox for one or more thermostats, with
  checks of the REST API rules before sending and the previous periods in the log.
- Ended holiday periods are deleted from the Fritzbox automatically, so they do not apply again
  next year; the year of each period is remembered across restarts.
- Binary sensor "Holiday active" per thermostat with the attributes `periods` (start and end
  with year) and `temperature`.
- Number "Holiday temperature" per thermostat. The last holiday temperature is remembered,
  because the Fritzbox drops it when a thermostat has no periods left.
- Holiday periods and the remembered holiday data are included in the diagnostics.

## [0.2.0] - 2026-11-29

### Changed

- **Breaking:** Thermostat groups of the Fritzbox no longer become devices. Their comfort/eco
  entities (from 0.1.x) are removed; use the member thermostats or an area instead.

### Added

- Action `get_schedule`: read the weekly schedule of thermostats as comfort windows per weekday.
- Action `set_schedule`: replace the complete weekly schedule on the Fritzbox, with checks of the
  REST API rules before sending and the previous schedule as response and in the log.
- Unit configurations (incl. weekly timer) are polled every 10 minutes and included in the diagnostics.
- Sensor "Schedule" per thermostat: current phase of the weekly schedule (`comfort`, `eco`, `off`)
  with the attributes `schedule`, `next_change` and `next_phase`; changes at the switch times
  without polling the Fritzbox.
- Switch "Schedule active" per thermostat: switches the weekly schedule on (`weekly`) or off
  (`disabled`). The last valid schedule is remembered across restarts and written back when
  switching on, in case the Fritzbox dropped it.
- The remembered schedules are included in the diagnostics.
- Attribute `fritzbox_group` of the schedule sensor: the Fritzbox group of the thermostat.
- Devices the Fritzbox no longer reports can be deleted in Home Assistant.

### Fixed

- Log in again when the Fritzbox answers HTTP 400 with error code 3001 ("no permission"), which
  it reportedly uses for an expired session instead of 401/403, e.g. after a Fritzbox restart.
- Show the error messages of the Fritzbox instead of the raw JSON response.
- The schedule actions no longer use `DeviceEntry.config_entries`, which is deprecated since
  Home Assistant 2026.10 and stops working in 2027.10.

## [0.1.3] - 2026-11-09

### Changed

- Use the Home Assistant brand assets from `brand/` so the integration icon is shown consistently in Home Assistant and HACS.

## [0.1.2] - 2026-11-09

### Fixed

- Keep the last valid thermostat values during short FRITZ!Box connectivity outages instead of immediately switching entities to unavailable.
- Align entity labels with AVM wording: "Komfort-Temperatur" and "Eco-Temperatur".

## [0.1.1] - 2026-10-25

### Changed

- Renamed "Reduced temperature" to "Eco temperature" (German: "Komfort-Temperatur" /
  "Eco-Temperatur") to match the built-in AVM FRITZ!SmartHome integration.
- **Breaking:** the eco entity has a new unique ID and entity ID
  (`number.<thermostat>_eco_temperature`). If you installed 0.1.0, remove and re-add
  the integration.
- Probe script: `--reduced` is now `--eco`.

## [0.1.0] - 2026-10-24

### Added

- Comfort and reduced (eco) temperature as `number` entities for every thermostat
- Config flow with connection check
- Re-authentication flow
- Diagnostics
- English and German translations
- Integration icon (`brand/`, shown in Home Assistant 2026.3+)
