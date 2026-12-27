# Proposal

## Why

Ein Review der gemeinsamen Urlaubsansicht fand vier Fehler: *Abwesenheit starten* kürzte den laufenden Urlaub eines verknüpften Raums. *Entfernen* löschte auch den Urlaub eines anderen Raums mit gleichem Beginn und anderem Ende. Chip und Markierung *läuft* nannten bei verschiedenen Enden das frühere. Der Temperaturhinweis hieß „optional“, während das Feld Pflicht war.

## What Changes

- Läuft in einem verknüpften Raum ein Urlaub, gilt eine neue Abwesenheit nur für die übrigen Räume, die die Karte nennt.
- *Entfernen* trifft nur Räume mit genau diesem Beginn und Ende.
- Der Chip nennt das späteste Ende, alle laufenden Zeiträume sind markiert.
- Der Hinweis passt zum Pflichtfeld und nennt nur dann eine Temperatur, wenn sie für alle Räume gleich ist.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Urlaub verknüpfter Räume.

## Impact

- **Code:** `frontend/fritz-thermostat-card.js`, `frontend/model.js`.
- **Tests:** `tests/frontend/model.test.mjs`.
