# Spec Delta

## ADDED Requirements

### Requirement: Konfiguration verknüpfter Räume
Die Karte MUST die optionalen Schlüssel `linked` (Wahrheitswert) und `title` (Text) annehmen und bei einem anderen Typ einen Konfigurationsfehler zeigen. Verknüpft MUST die Karte nur sein, wenn `linked: true` gesetzt ist und sie mehr als einen Raum hat. Sonst MUST sie sich wie bisher verhalten.

#### Scenario: Ohne linked
- **WHEN** die Karte zwei Sensoren *Zeitplan* ohne `linked` zeigt
- **THEN** bietet sie die Raumauswahl und beim Speichern „Auch speichern für“ wie bisher

#### Scenario: linked mit einem Raum
- **WHEN** die Karte mit `linked: true` und nur einem Sensor *Zeitplan* konfiguriert ist
- **THEN** verhält sie sich wie eine Karte mit diesem einen Raum

### Requirement: Anzeige verknüpfter Räume
Verknüpft MUST die Karte Plan, Status und Temperaturen des ersten Raums zeigen, ohne Raumauswahl. Als Überschrift MUST sie `title` zeigen, sonst die Raumnamen, und darunter die Räume nennen, für die Änderungen gelten. Unterscheiden sich die Räume in Plan, Zeitplan-Schalter, Komfort- oder Eco-Temperatur, MUST ein Hinweis nennen, worin, und dass die Werte des ersten Raums angezeigt sind.

#### Scenario: Zwei Regler eines Zimmers
- **WHEN** die Karte mit `linked: true`, `title: Bad` und den Sensoren *Zeitplan* der Regler „Bad links“ und „Bad rechts“ konfiguriert ist
- **THEN** zeigt sie die Überschrift „Bad“, nennt beide Regler und hat keine Raumauswahl

#### Scenario: Unterschiedliche Komfort-Temperatur
- **WHEN** der linke Regler 21 °C und der rechte 22 °C als Komfort-Temperatur hat
- **THEN** nennt der Hinweis „Komfort“, und das Feld zeigt 21 °C

### Requirement: Schreiben für verknüpfte Räume
Verknüpft MUST jede Änderung für alle Räume gelten:
- *Speichern* schreibt den Plan mit einem Aufruf von `set_schedule` auf alle Räume, ohne Auswahl weiterer Räume.
- Komfort- und Eco-Temperatur gehen an alle Räume.
- Der Chip *Zeitplan aktiv* schaltet alle Räume entgegen dem Zustand des gezeigten Raums.
- Urlaub und Abwesenheit gelten ohne Häkchen „für alle Räume“ für alle Räume. *Entfernen* trifft jeden Raum mit einem Zeitraum desselben Beginns.

#### Scenario: Speichern für beide
- **WHEN** in einer verknüpften Karte mit zwei Räumen ein Block verschoben und *Speichern* gewählt wird
- **THEN** geht ein Aufruf von `set_schedule` an beide Sensoren *Zeitplan*, und die Leiste zeigt keine Auswahl „Auch speichern für“

#### Scenario: Zeitplan ausschalten
- **WHEN** der gezeigte Raum seinen Zeitplan aktiv hat und *Zeitplan aktiv* angetippt wird
- **THEN** werden die Schalter *Zeitplan aktiv* beider Räume ausgeschaltet
