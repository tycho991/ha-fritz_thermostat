# Proposal

## Why

Nach dem Schreiben wartet der Nutzer unnötig oder sieht kurz den alten Wert: Jede Zeitplan-Abfrage liest auch die Geräteübersicht der Box, und die Komfort-/Eco-Number aktualisiert sich verzögert. Außerdem wechselt der Hersteller auf der Geräteseite bei jedem Neustart hin und her, eine Aktion kann an Geräten fremder Integrationen scheitern, und die Doku nennt nicht den Namen, unter dem die Box den FRITZ!DECT 301 meldet.

## What Changes

- Die Geräteübersicht (Modell, Firmware) wird alle 10 Minuten unabhängig vom Zeitplan gelesen, nicht mehr nach jedem Schreiben.
- Komfort- und Eco-Temperatur zeigen nach dem Setzen sofort den Wert der Box, auch bei mehreren Änderungen kurz nacheinander.
- Der Hersteller auf der Geräteseite bleibt der von der Box gemeldete; „AVM“ steht nur, solange keiner bekannt ist.
- Aktionen mit Bereich, Label oder Gerät als Ziel scheitern nicht mehr an Geräten, deren Kennung kein Paar ist.
- README (de/en) und die Vorlage für Fehlerberichte nennen „FRITZ!DECT 301“ auch als „FRITZ!Smart Thermo 301“. CHANGELOG.

Bewusst **nicht** in diesem Change: neue Regler ohne Neuladen der Integration anlegen, Schreibwerte vorab anzeigen, bevor die Box sie bestätigt.

## Capabilities

### New Capabilities

- `device-info`: Hersteller, Modell und Firmware der Regler auf der Geräteseite, wann sie gelesen werden und was bei Fehlern gilt.
- `preset-temperatures`: Verhalten der Komfort- und Eco-Temperatur nach dem Setzen.

### Modified Capabilities

- `weekly-schedule`: Die Zielauswahl der Aktionen verträgt Geräte anderer Integrationen mit beliebigen Kennungen.

## Impact

- **Code:** `coordinator.py` (eigener Coordinator für Geräte), `__init__.py`, `entity.py`, `number.py`, `services.py`, `diagnostics.py`.
- **Tests:** `test_device_info.py`, `test_number.py`, `test_services.py`, `test_groups.py`.
- **Doku:** `README.md`, `README.de.md`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `CHANGELOG.md`.
- **Fritzbox:** weniger Anfragen: `overview/devices` nur noch alle 10 Minuten, dafür nach jeder gesetzten Komfort-/Eco-Temperatur genau ein `overview/units`.
