# Proposal

## Why

Das Code-Review fand zwei Fehler in den Karten: Nach dem Speichern kann die Thermostat-Karte dauerhaft „ungespeicherte Änderungen“ zeigen und spätere Änderungen ohne Hinweis verwerfen. Und in der Regler-Karte kann die Kalender-Schaltfläche nach dem Verlassen des Dashboards mit offenem Dialog nicht mehr reagieren.

## What Changes

- Nach erfolgreichem Speichern gilt ein Plan als gespeichert, sobald der Sensor denselben Plan zeigt, auch wenn die Box sich berührende Blöcke zusammenfasst.
- Änderungen, die der Nutzer nach dem Speichern macht, bleiben erhalten, wenn der gespeicherte Plan eintrifft.
- Ein Phasenwechsel oder ein kurz nicht verfügbarer Sensor gilt nicht mehr als eingetroffener Plan.
- Verlässt der Nutzer das Dashboard mit offenem Dialog, schließt die Regler-Karte ihn. Ungespeicherte Änderungen bleiben wie beim normalen Schließen erhalten.
- CHANGELOG.

Bewusst **nicht** in diesem Change: sich berührende Blöcke schon beim Bearbeiten zusammenfassen, den Dialog nach der Rückkehr wieder öffnen.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Verhalten zwischen dem Speichern und dem Eintreffen des gespeicherten Plans.
- `thermostat-dial-card`: Dialog beim Verlassen der Ansicht.

## Impact

- **Code:** `frontend/model.js`, `frontend/fritz-thermostat-card.js`, `frontend/fritz-thermostat-dial.js`.
- **Tests:** `tests/frontend/model.test.mjs`; Browserprüfung in `ha-dev`.
- Keine Änderung an Integration, Aktionen oder Konfiguration der Karten.
