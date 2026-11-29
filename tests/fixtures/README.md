# Test fixtures

`thermostat_config.json` is the response of
`GET /api/v0/smarthome/configuration/units/{UID}` for one FRITZ!DECT 301 (FRITZ!OS 8.51,
thermostat firmware 05.34), dumped with `tools/fritz_probe.py --get <UID>`.

Anonymized: UID, AIN, device, parent and group UIDs, the name and the external sensor UIDs are
placeholders; the temperature statistics are cut to four values per series. Timer, temperatures,
holiday and summer period are real. Note that the FRITZ!Box returns the weekly list unsorted.

`thermostat_config_holiday.json` is the same unit with a holiday period and an enabled summer
period, as the box returned them on 2026-11-29: `holidayPeriods` after writing a period from
20 December 08:00 to 3 January 00:00 with 16 °C (`deleteAfterEndActive` is added by the box),
`summerPeriod` from another FRITZ!DECT 301 of the same box (1 June to 31 August 00:00).
