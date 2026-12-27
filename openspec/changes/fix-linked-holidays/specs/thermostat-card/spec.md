# Spec Delta

## MODIFIED Requirements

### Requirement: Anzeige verknüpfter Räume
Verknüpft MUST die Karte Plan, Status und Temperaturen des ersten Raums zeigen, ohne Raumauswahl. Als Überschrift MUST sie `title` zeigen, sonst die Raumnamen, und darunter die Räume nennen, für die Änderungen gelten. Unterscheiden sich die Räume in Plan, Zeitplan-Schalter, Komfort-, Eco- oder Urlaubstemperatur, MUST ein Hinweis nennen, worin, und dass die Werte des ersten Raums angezeigt sind.

#### Scenario: Zwei Regler eines Zimmers
- **WHEN** die Karte mit `linked: true`, `title: Bad` und den Sensoren *Zeitplan* der Regler „Bad links“ und „Bad rechts“ konfiguriert ist
- **THEN** zeigt sie die Überschrift „Bad“, nennt beide Regler und hat keine Raumauswahl

#### Scenario: Unterschiedliche Komfort-Temperatur
- **WHEN** der linke Regler 21 °C und der rechte 22 °C als Komfort-Temperatur hat
- **THEN** nennt der Hinweis „Komfort“, und das Feld zeigt 21 °C

## ADDED Requirements

### Requirement: Urlaub verknüpfter Räume
Verknüpft MUST Urlaubs-Chip und Urlaubsliste die Zeiträume aller Räume zeigen; ein Zeitraum, den nicht alle haben, MUST seine Räume nennen. Läuft in einem Raum ein Urlaub, MUST er sich beenden lassen, und solange nicht alle im Urlaub sind, MUST sich eine Abwesenheit starten lassen. Ist für einen der Räume keine Urlaubstemperatur bekannt, MUST das Feld ein Pflichtfeld sein.

#### Scenario: Urlaub nur am zweiten Thermostat
- **WHEN** nur der zweite Raum einen Zeitraum hat
- **THEN** zeigt die Karte ihn mit dessen Namen, und *Entfernen* ruft `clear_holidays` nur für diesen Raum auf
