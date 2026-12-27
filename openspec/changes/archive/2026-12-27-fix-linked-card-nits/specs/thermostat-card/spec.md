# Spec Delta

## MODIFIED Requirements

### Requirement: Anzeige verknüpfter Räume
Verknüpft MUST die Karte Plan, Status und Temperaturen des ersten Raums zeigen, ohne Raumauswahl. Als Überschrift MUST sie `title` zeigen, sonst die Raumnamen, und darunter die Räume nennen, für die Änderungen gelten. Unterscheiden sich die Räume in Plan, Zeitplan-Schalter, Komfort-, Eco- oder Urlaubstemperatur, MUST ein Hinweis nennen, worin, und dass die Werte des ersten Raums angezeigt sind. Nicht verfügbare Werte zählen nicht als Unterschied.

#### Scenario: Zwei Regler eines Zimmers
- **WHEN** die Karte mit `linked: true`, `title: Bad` und den Sensoren *Zeitplan* der Regler „Bad links“ und „Bad rechts“ konfiguriert ist
- **THEN** zeigt sie die Überschrift „Bad“, nennt beide Regler und hat keine Raumauswahl

#### Scenario: Unterschiedliche Komfort-Temperatur
- **WHEN** der linke Regler 21 °C und der rechte 22 °C als Komfort-Temperatur hat
- **THEN** nennt der Hinweis „Komfort“, und das Feld zeigt 21 °C

#### Scenario: Ein Regler nicht lesbar
- **WHEN** einer von zwei Reglern nicht verfügbar ist und die lesbaren Werte gleich sind
- **THEN** zeigt die Karte keinen Hinweis auf Unterschiede

### Requirement: Unbekannte Urlaubszeiträume
Sind die Zeiträume eines Thermostats unbekannt, MUST die Karte „nicht verfügbar“ anzeigen und nicht, dass kein Urlaub geplant ist. Meldet die Box, dass ein Urlaub läuft, MUST der Chip das zeigen.

#### Scenario: Zeiträume unbekannt
- **WHEN** das Attribut `periods` des Binary Sensors leer (`null`) ist
- **THEN** zeigt die Urlaubsliste „nicht verfügbar“, ebenso der Urlaubs-Chip, solange kein Urlaub läuft

#### Scenario: Späterer Urlaub in einem anderen Raum
- **WHEN** die Zeiträume eines verknüpften Raums unbekannt sind, ein anderer einen Urlaub im nächsten Jahr hat und keiner läuft
- **THEN** zeigt der Urlaubs-Chip „nicht verfügbar“
