# Proposal

## Why

Die Karten zeigten in vier Fällen einen falschen Stand: Nach einer getippten Temperatur und direktem Druck auf einen Block zeichnete die Thermostat-Karte keine Änderungen mehr. Die Drehregler-Karte markierte gespeicherte Pläne weiter als ungespeichert, wenn der Dialog während des Speicherns geschlossen wurde, und ihr Kalender-Symbol blieb nach einem einzelnen Verbindungsfehler gesperrt. Das Urlaubsformular verlangte bei einem nicht lesbaren Thermostat eine Temperatur.

## What Changes

- Ein Druck auf einen Block, der gerade neu gezeichnet wird, beginnt kein Ziehen.
- Der Punkt am Kalender-Symbol verschwindet, sobald der Plan gespeichert ist.
- Eine gescheiterte Zuordnung wird nach 10 Sekunden wiederholt.
- Bei unbekannten Zeiträumen ist die Urlaubstemperatur freiwillig.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Ziehen nach einer Eingabe, Urlaubsformular.
- `thermostat-dial-card`: Markierung ungespeicherter Änderungen, Zuordnung nach Fehlern.

## Impact

- **Code:** `frontend/fritz-thermostat-card.js`, `frontend/fritz-thermostat-dial.js`.
