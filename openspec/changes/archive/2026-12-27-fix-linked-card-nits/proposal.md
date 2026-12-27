# Proposal

## Why

Ein Review fand drei Kleinigkeiten: Konnte ein verknüpfter Raum nicht gelesen werden, nannte der Chip trotzdem einen späteren Urlaub eines anderen als nächsten. Ein nicht lesbares Thermostat galt als anders eingestellt. Eine Anforderung zum Urlaubssensor sagte nicht, was nicht gelesen wurde.

## What Changes

- Solange Zeiträume unbekannt sind und kein Urlaub läuft, zeigt der Chip „nicht verfügbar“.
- Nicht verfügbare Werte zählen nicht als Unterschied.
- Wortlaut der Anforderung zum Binary Sensor.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Chip bei unbekannten Zeiträumen, Hinweis auf Unterschiede.
- `holiday-entities`: Wortlaut.

## Impact

- **Code:** `frontend/fritz-thermostat-card.js`.
