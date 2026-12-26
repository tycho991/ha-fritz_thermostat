# Proposal

## Why

Änderte sich der Plan während eines Ziehens, ersetzte die Karte den falschen Block oder stürzte bis zum Neuladen ab. Verschwand der gezogene Block von der Seite, zeichnete sie keine Änderungen mehr. Nach einem einzelnen gescheiterten Laden der Texte zeigte sie Fehlerschlüssel statt Sätzen.

## What Changes

- Ein Ziehen wird verworfen, wenn der gezogene Block im Plan nicht mehr an seiner Stelle steht oder von der Seite verschwindet.
- Die Texte werden nach frühestens 10 Sekunden erneut geladen.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Ziehen bei Änderungen, Meldungstexte.

## Impact

- **Code:** `frontend/fritz-thermostat-card.js`.
