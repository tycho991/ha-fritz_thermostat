# Proposal

## Why

Verknüpfte Räume zeigten nur die Urlaube des ersten. Ein Urlaub, der nur am zweiten Thermostat lag, war unsichtbar, ließ sich nicht entfernen und löste keinen Hinweis aus, während das Thermostat auf der Urlaubstemperatur blieb.

## What Changes

- Chip, Liste, Abwesenheit und *Entfernen* gelten für alle verknüpften Räume; Zeiträume, die nicht alle haben, nennen ihre Räume.
- Der Hinweis auf Unterschiede umfasst die Urlaubstemperatur.
- Die Temperatur ist Pflicht, wenn für einen der Räume keine bekannt ist.
- Doku.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Urlaub verknüpfter Räume, Hinweis auf Unterschiede.

## Impact

- **Code:** `frontend/fritz-thermostat-card.js`, `frontend/model.js`.
- **Tests:** `tests/frontend/model.test.mjs`.
