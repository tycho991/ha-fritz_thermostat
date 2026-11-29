# Test fixtures

`thermostat_config.json` is the response of
`GET /api/v0/smarthome/configuration/units/{UID}` for one FRITZ!DECT 301 (FRITZ!OS 8.51,
thermostat firmware 05.34), dumped with `tools/fritz_probe.py --get <UID>`.

Anonymized: UID, AIN, device, parent and group UIDs, the name and the external sensor UIDs are
placeholders; the temperature statistics are cut to four values per series. Timer, temperatures,
holiday and summer period are real. Note that the FRITZ!Box returns the weekly list unsorted.
