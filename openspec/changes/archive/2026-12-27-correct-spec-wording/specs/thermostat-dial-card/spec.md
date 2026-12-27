# Spec Delta

## MODIFIED Requirements

### Requirement: Höhe im Abschnitts-Layout
Die Karte MUST im Abschnitts-Layout innerhalb der ihr zugewiesenen Höhe bleiben, vom ersten Anzeigen an und nach Zustandsänderungen, und darf keine benachbarte Karte überdecken.

#### Scenario: Antippen
- **WHEN** die Karte im Abschnitts-Layout auf einem schmalen Bildschirm angetippt wird und sich ein Zustand ändert
- **THEN** ragt sie nicht in den Abschnitt darunter

#### Scenario: Mit Hinweistext
- **WHEN** die Karte den Hinweis anzeigt, dass ein Eintrag in `schedule_entity` kein Sensor *Zeitplan* ist
- **THEN** liegen Hinweis und Thermostatkarte innerhalb der Höhe, und die Knöpfe der Thermostatkarte bleiben sichtbar
