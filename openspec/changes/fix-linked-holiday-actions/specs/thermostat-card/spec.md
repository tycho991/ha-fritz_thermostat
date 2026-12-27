# Spec Delta

## MODIFIED Requirements

### Requirement: Schreiben für verknüpfte Räume
Verknüpft MUST jede Änderung für alle Räume gelten:
- *Speichern* schreibt den Plan mit einem Aufruf von `set_schedule` auf alle Räume, ohne Auswahl weiterer Räume.
- Komfort- und Eco-Temperatur gehen an alle Räume.
- Der Chip *Zeitplan aktiv* schaltet alle Räume entgegen dem Zustand des gezeigten Raums.
- Urlaub und Abwesenheit gelten ohne Häkchen „für alle Räume“ für alle Räume. *Entfernen* trifft jeden Raum mit genau diesem Zeitraum (Beginn und Ende).
- Läuft in einem Teil der Räume ein Urlaub, gilt eine neue Abwesenheit nur für die übrigen.

#### Scenario: Speichern für beide
- **WHEN** in einer verknüpften Karte mit zwei Räumen ein Block verschoben und *Speichern* gewählt wird
- **THEN** geht ein Aufruf von `set_schedule` an beide Sensoren *Zeitplan*, und die Leiste zeigt keine Auswahl „Auch speichern für“

#### Scenario: Zeitplan ausschalten
- **WHEN** der gezeigte Raum seinen Zeitplan aktiv hat und *Zeitplan aktiv* angetippt wird
- **THEN** werden die Schalter *Zeitplan aktiv* beider Räume ausgeschaltet

### Requirement: Urlaub verknüpfter Räume
Verknüpft MUST Urlaubs-Chip und Urlaubsliste die Zeiträume aller Räume zeigen; ein Zeitraum, den nicht alle haben, MUST seine Räume nennen. Läuft in einem Raum ein Urlaub, MUST er sich beenden lassen, und für verfügbare Räume ohne Urlaub MUST sich eine Abwesenheit starten lassen, ohne laufende Urlaube zu ändern. Chip und Liste MUST bei verschiedenen Enden das späteste und jeden laufenden Zeitraum zeigen. Ist für einen der Räume keine Urlaubstemperatur bekannt, MUST das Feld ein Pflichtfeld sein.

#### Scenario: Urlaub nur am zweiten Thermostat
- **WHEN** nur der zweite Raum einen Zeitraum hat
- **THEN** zeigt die Karte ihn mit dessen Namen, und *Entfernen* ruft `clear_holidays` nur für diesen Raum auf

#### Scenario: Abwesenheit neben laufendem Urlaub
- **WHEN** ein Raum bis zum 9. Januar im Urlaub ist und für die Karte eine Abwesenheit gestartet wird
- **THEN** geht `start_absence` nur an den anderen Raum, und der laufende Urlaub bleibt

#### Scenario: Gleicher Beginn, anderes Ende
- **WHEN** ein Raum vom 20.12. bis 02.01. und der andere vom 20.12. bis 09.01. im Urlaub ist
- **THEN** nennt der Chip den 09.01., und *Entfernen* beim ersten Zeitraum trifft nur dessen Raum
