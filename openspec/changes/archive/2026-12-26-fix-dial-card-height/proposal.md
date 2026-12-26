# Proposal

## Why

Im Abschnitts-Layout ragte die Drehregler-Karte nach dem ersten Antippen 74 px in die darunterliegende Karte, deren Bedienelemente und die eigenen Knöpfe dann nicht mehr erreichbar waren. Die Karte meldete dem Layout die feste Höhe der HA-Thermostatkarte, gab sie aber an diese nicht weiter, und das Layout fragte die Höhe erst nach einer Zustandsänderung erneut ab.

## What Changes

- Die Karte gibt die Höhe ihrer Zelle an die Thermostatkarte weiter.
- Sie meldet dem Layout, sobald die innere Karte bereit ist.
- Mit Hinweistext belegt sie eine Rasterzeile mehr.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-dial-card`: Höhe im Abschnitts-Layout.

## Impact

- **Code:** `frontend/fritz-thermostat-dial.js`.
