# Proposal

## Why

Nach einer Passwortänderung meldete sich die Integration alle 10 Minuten je Thermostat erneut mit dem falschen Passwort an und konnte so die Anmeldesperre der Box aufrechterhalten. Eine Sperre durch andere Geräte hielt sie für falsche Zugangsdaten und stoppte bis zur erneuten Anmeldung durch den Nutzer. Fehler mit HTTP 5xx zeigten die ganze Antwort der Box.

## What Changes

- Von der Box abgelehnte Zugangsdaten werden nicht noch einmal gesendet, bis neue eingegeben sind.
- Meldet die Box vor der Anmeldung eine Sperre (`BlockTime`), gilt das als vorübergehender Verbindungsfehler; es wird keine Anmeldung versucht.
- Das Formular nennt die Sperre.
- Meldungen zu HTTP 5xx werden wie die zu 4xx gekürzt.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `box-connection`: abgelehnte Anmeldung, Anmeldesperre, Fehlertexte.

## Impact

- **Code:** `api.py`, `config_flow.py`, Übersetzungen.
- **Tests:** `test_api.py`, `test_config_flow.py`.
