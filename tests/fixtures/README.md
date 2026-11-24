# Test fixtures

`thermostat_config.json` is the response of
`GET /api/v0/smarthome/configuration/units/{UID}` for one FRITZ!DECT 301.

**Currently synthetic**, built from the OpenAPI specification (weekly plan from the
project plan). Task 2.2 of the OpenSpec change `add-weekly-schedule-actions` replaces it
with an anonymized dump from a real FRITZ!Box (`tools/fritz_probe.py --get <UID>`); UID,
AIN and name must stay the placeholder values used here.
