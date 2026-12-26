# Proposal

## Why

Ein Code-Review fand drei Stellen, an denen Home Assistant Veraltetes oder Unlesbares zeigt: Die Number *Urlaubstemperatur* behält den alten Wert, wenn die Zeiträume inzwischen in der Fritzbox gelöscht wurden. Der Binary Sensor zeigt Zeiträume eines Thermostats, das seit über 25 Minuten nicht lesbar ist. Ein abgelehnter Komfort- oder Eco-Wert setzt die ganze HTTP-Antwort in die Meldung.

## What Changes

- Nach dem Setzen der Urlaubstemperatur wird immer neu geladen.
- Ist die Konfiguration nicht aktuell, sind `periods` und `temperature` leer (`null`); die Karte zeigt dann „nicht verfügbar“ statt „keine Zeiträume“.
- Die Meldung für Komfort und Eco kürzt die Antwort der Box wie alle anderen Meldungen.
- CHANGELOG.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `holiday-entities`: Attribute bei nicht lesbarem Thermostat, Anzeige nach dem Setzen.
- `preset-temperatures`: Fehlermeldung beim Setzen.
- `thermostat-card`: unbekannte Urlaubszeiträume.

## Impact

- **Code:** `number.py`, `binary_sensor.py`, `frontend/fritz-thermostat-card.js`.
- **Tests:** `test_number.py`, `test_binary_sensor.py`.
- **Nutzer:** Templates auf `periods` müssen `null` vertragen.
