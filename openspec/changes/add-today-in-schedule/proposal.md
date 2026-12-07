# Proposal

## Why

Im Wochenraster der Thermostat-Karte sieht man nicht, welcher Tag heute ist und wo im Plan man gerade steht. Wer prüfen will, ob gleich geheizt wird, muss den Wochentag suchen und die Uhrzeit auf der Achse schätzen. Das gilt vor allem auf dem Handy, wo die Achse nur alle sechs Stunden beschriftet ist.

## What Changes

- Die Zeile des heutigen Wochentags ist hervorgehoben: ein Band in der Akzentfarbe hinter Kürzel, Spur und Werkzeugen, mit einem Strich am linken Rand. Das Kürzel ist fett und in der Akzentfarbe.
- Eine senkrechte Linie zeigt die aktuelle Uhrzeit. Auf der heutigen Spur ist sie kräftig, auf den übrigen Tagen blass. Über dem Raster steht die Uhrzeit (z. B. „17:34“) als kleine Marke. Achsenzahlen, die sie verdecken würde, werden ausgeblendet.
- Die Linie rückt jede volle Minute weiter. Um Mitternacht wechselt die Hervorhebung auf den nächsten Tag.
- Tag und Uhrzeit richten sich nach der Zeitzone von Home Assistant, nicht nach der des Geräts.
- Linie und Band nehmen keine Eingaben an. Blöcke ziehen, antippen und die Werkzeuge funktionieren wie bisher.
- Weil der Wochenplan-Dialog der Karte mit Regler dieselbe Karte zeigt, gilt das auch dort.
- README (de/en), `docs/cards*.md` und CHANGELOG beschreiben die Anzeige.

Bewusst **nicht** in diesem Change: eine Option zum Abschalten, das Abdunkeln der vergangenen Stunden des Tages, eine Hervorhebung des gerade laufenden Blocks und eine Anzeige im Tab *Urlaub*.

Grundlage ist das Mockup „Heute im Wochenplan“ (Varianten *Zeile* und *Über alle Tage*).

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-card`: Das Wochenraster zeigt den heutigen Tag und die aktuelle Uhrzeit.

## Impact

- **Code:** `frontend/model.js` (Wochentag und Minute in einer Zeitzone), `frontend/fritz-thermostat-card.js` (Raster, Styles, Minutentakt).
- **Tests:** `tests/frontend/model.test.mjs`.
- **Nutzer:** nur Anzeige. Keine neuen Optionen, keine neuen Entitäten, keine zusätzlichen Anfragen an die Fritzbox oder an Home Assistant.
- **Leistung:** ein Timer je sichtbarer Karte, einmal pro Minute. Er ändert nur eine CSS-Variable und einen Text und baut das Raster nicht neu.
