# Spec Delta

## ADDED Requirements

### Requirement: Heutiger Tag im Wochenraster
Das Wochenraster MUST die Zeile des heutigen Wochentags hervorheben, in der Zeitzone von Home Assistant. Die Hervorhebung MUST sich vom übrigen Raster im hellen wie im dunklen Theme deutlich abheben und für Screenreader als heutiges Datum erkennbar sein. Um Mitternacht MUST sie ohne Neuladen der Seite auf den nächsten Tag wechseln. Sie MUST auch gelten, wenn der Plan deaktiviert oder leer ist oder ungespeicherte Änderungen hat.

#### Scenario: Montag
- **WHEN** es in der Zeitzone von Home Assistant Montag ist
- **THEN** ist die Zeile *Mo* hervorgehoben und keine andere

#### Scenario: Gerät in anderer Zeitzone
- **WHEN** Home Assistant auf `Europe/Berlin` steht, das Gerät auf `America/New_York`, und es in Berlin Dienstag 01:00 ist
- **THEN** ist die Zeile *Di* hervorgehoben

#### Scenario: Mitternacht
- **WHEN** die Karte über Mitternacht von Sonntag auf Montag offen ist
- **THEN** wechselt die Hervorhebung spätestens eine Minute nach Mitternacht von *So* auf *Mo*

#### Scenario: Ziehen über Mitternacht
- **WHEN** ein Block gezogen wird, während der Tag wechselt
- **THEN** bricht das Ziehen nicht ab, und die Hervorhebung wechselt nach dem Loslassen

### Requirement: Marker der aktuellen Uhrzeit
Das Wochenraster MUST die aktuelle Uhrzeit in der Zeitzone von Home Assistant als senkrechte Linie zeigen: kräftig auf der Spur des heutigen Tages, blass auf den übrigen, über den Blöcken. Über dem Raster MUST die Uhrzeit als Text stehen, ohne von Achsenzahlen überdeckt zu werden. Die Linie MUST spätestens eine Minute nach jeder vollen Minute an der neuen Stelle stehen.

#### Scenario: Uhrzeit anzeigen
- **WHEN** es Montag 17:34 ist
- **THEN** steht die Linie bei 17:34 auf der Achse, kräftig in der Zeile *Mo*, und über dem Raster steht „17:34“

#### Scenario: Linie rückt weiter
- **WHEN** die Karte von 17:34 bis 17:36 offen ist
- **THEN** steht die Linie danach bei 17:36, ohne dass die Seite neu geladen wurde

#### Scenario: Achsenzahl unter der Uhrzeit
- **WHEN** die Karte schmal ist und es 17:50 ist
- **THEN** ist die Achsenzahl 18 ausgeblendet, die übrigen sind sichtbar

#### Scenario: Seite war im Hintergrund
- **WHEN** die App eine Stunde im Hintergrund war und wieder geöffnet wird
- **THEN** zeigt die Linie sofort die aktuelle Uhrzeit

#### Scenario: Dialog der Karte mit Regler
- **WHEN** der Wochenplan-Dialog der Karte mit Regler geöffnet wird
- **THEN** zeigt sein Raster den heutigen Tag und die Linie der aktuellen Uhrzeit wie die Thermostat-Karte

### Requirement: Marker stört die Bedienung nicht
Linie, Uhrzeit und Hervorhebung des Tages MUST keine Eingaben annehmen. Das Weiterrücken der Linie MUST weder Fokus noch Auswahl noch ein laufendes Ziehen beenden.

#### Scenario: Block unter der Linie
- **WHEN** die Linie über einem Komfort-Block steht und dieser Block angetippt oder gezogen wird
- **THEN** wird der Block ausgewählt oder verschoben wie ohne Linie

#### Scenario: Ziehen über einen Minutenwechsel
- **WHEN** ein Block gezogen wird und dabei eine volle Minute vergeht
- **THEN** bricht das Ziehen nicht ab, und der Block bleibt ausgewählt

#### Scenario: Fokus bleibt
- **WHEN** ein Block den Tastaturfokus hat und eine volle Minute vergeht
- **THEN** hat derselbe Block weiter den Fokus
