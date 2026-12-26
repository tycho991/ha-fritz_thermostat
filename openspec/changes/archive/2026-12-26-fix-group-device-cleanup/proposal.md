# Proposal

## Why

Ein Code-Review bemängelte, dass das Entfernen alter Gruppen-Geräte die UID der Gruppe mit der Gerätekennung vergleicht, die aus der AIN gebildet wird. Auf der eigenen Box sind beide bei Gruppen gleich (alte Registry: `grpC81636-…`), dort wirkt das Aufräumen. Die API sichert die Gleichheit aber nicht zu.

## What Changes

- Das Aufräumen erkennt Gruppen-Geräte an AIN oder UID der gemeldeten Gruppen und lässt Geräte von Reglern immer stehen.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `fritzbox-groups`: Erkennung alter Gruppen-Geräte.

## Impact

- **Code:** `api.py`, `coordinator.py`, `__init__.py`.
- **Tests:** `test_groups.py`.
- Vorbeugende Härtung; kein CHANGELOG-Eintrag über eine Zeile hinaus.
