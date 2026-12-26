# Proposal

## Why

Die Number *Urlaubstemperatur* nahm Werte zwischen den 0,5er-Schritten an und merkte sie sich; spätere Urlaubsaktionen schickten sie an die Box. Übernahm die Box bei `set_schedule` einen Plan, ohne rechtzeitig zu antworten, fehlte der alte Plan in der Antwort und stand nur auf Stufe INFO im Log, die Home Assistant normalerweise nicht aufzeichnet.

## What Changes

- Die Urlaubstemperatur wird auf 0,5 °C gerundet, auch früher gemerkte Werte.
- Nach einem gescheiterten Schreiben steht der alte Plan unter `failed.<device_id>.previous`, und das Log enthält alle Sicherungen des Aufrufs als Warnung.
- README (de/en).

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `holiday-entities`: Schrittweite der Urlaubstemperatur.
- `weekly-schedule`: Sicherung bei gescheitertem Schreiben.

## Impact

- **Code:** `number.py`, `holiday.py`, `coordinator.py`, `services.py`.
- **Tests:** `test_number.py`, `test_services.py`.
- **Schnittstelle:** neues Feld `previous` unter `failed`.
