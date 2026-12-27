# Spec Delta

## MODIFIED Requirements

### Requirement: Ungespeicherte Änderungen im Dialog
Schließt der Nutzer den Dialog mit ungespeicherten Änderungen am Wochenplan, MUST die Karte diese Änderungen behalten, solange die Seite geöffnet bleibt. Beim nächsten Öffnen MUST der Dialog sie mit der Leiste zum Speichern und Verwerfen zeigen. Das Symbol MUST in dieser Zeit erkennbar markieren, dass ungespeicherte Änderungen vorliegen. Sind sie gespeichert, MUST die Markierung verschwinden, auch wenn der Dialog während des Speicherns geschlossen wurde.

#### Scenario: Wieder öffnen
- **WHEN** im Dialog ein Block verschoben, der Dialog ohne Speichern geschlossen und wieder geöffnet wird
- **THEN** zeigt das Raster den verschobenen Block, und *Speichern* und *Verwerfen* sind verfügbar

#### Scenario: Während des Speicherns geschlossen
- **WHEN** der Nutzer speichert und den Dialog schließt, bevor die Box geantwortet hat
- **THEN** verschwindet die Markierung, sobald der neue Plan angekommen ist

## ADDED Requirements

### Requirement: Zuordnung nach einem Verbindungsfehler
Lassen sich die Angaben für die Zuordnung über die AIN nicht lesen, MUST die Karte es ohne Neuladen der Seite erneut versuchen, höchstens alle 10 Sekunden.

#### Scenario: Verbindung kurz unterbrochen
- **WHEN** das Lesen der Entitäts-Angaben beim Laden scheitert und die Gerätenamen nicht übereinstimmen
- **THEN** ist das Kalender-Symbol gesperrt und wird benutzbar, sobald ein späterer Versuch gelingt
