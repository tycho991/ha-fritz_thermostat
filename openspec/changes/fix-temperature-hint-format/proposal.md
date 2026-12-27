# Proposal

## Why

Der Hinweis unter dem Urlaubsformular zeigte in der deutschen Oberfläche „16.0 °C“, während das Feld darüber „16,0“ zeigt.

## What Changes

- Die Temperatur im Hinweis bekommt das Dezimalzeichen der Sprache.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Zahlenformat im Hinweis.

## Impact

- **Code:** `frontend/fritz-thermostat-card.js`.
