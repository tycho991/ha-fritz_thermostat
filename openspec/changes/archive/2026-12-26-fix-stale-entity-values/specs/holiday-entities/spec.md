# Spec Delta

## MODIFIED Requirements

### Requirement: Attribute des Binary Sensors
Der Binary Sensor MUST die Zeiträume des Thermostats als Attribut `periods` bereitstellen: eine nach Beginn sortierte Liste mit `start` und `end`, jeweils Datum und Uhrzeit mit Zeitzone im zugeordneten Jahr. Das Attribut `temperature` MUST die auf der Box hinterlegte Urlaubstemperatur in °C enthalten oder leer sein, wenn keine hinterlegt ist. Ist die Konfiguration des Thermostats nicht aktuell lesbar, MUST beide Attribute leer (`null`) sein.

#### Scenario: Geplanter Urlaub
- **WHEN** das Thermostat einen Zeitraum vom 20. Dezember 2026 08:00 bis 4. Januar 2027 00:00 mit 16 °C hat
- **THEN** enthält `periods` den Eintrag `start` 2026-12-20T08:00:00+01:00 und `end` 2027-01-04T00:00:00+01:00, und `temperature` ist 16

#### Scenario: Keine Zeiträume
- **WHEN** das Thermostat keine Zeiträume hat
- **THEN** ist `periods` eine leere Liste und `temperature` leer

#### Scenario: Thermostat nicht mehr lesbar
- **WHEN** die Konfiguration eines Thermostats mit einem Urlaub seit mehr als 25 Minuten nicht gelesen werden konnte
- **THEN** sind `periods` und `temperature` leer (`null`)

### Requirement: Urlaubstemperatur einstellen
Wird die Number gesetzt, MUST die Integration die Temperatur als zuletzt bekannte Urlaubstemperatur merken und, wenn das Thermostat Zeiträume hat, an die Box senden, ohne die Zeiträume zu ändern. Ohne Zeiträume MUST nichts gesendet werden, weil die Box die Temperatur dann nicht speichert. Danach MUST der neue Wert sofort angezeigt werden. Lehnt die Box ab, MUST eine Meldung mit Thermostat und Fehler erscheinen und der alte Wert bleiben.

#### Scenario: Temperatur ändern
- **WHEN** die Number eines Thermostats mit zwei Zeiträumen auf 15 gesetzt wird
- **THEN** hat das Thermostat die Urlaubstemperatur 15 °C und weiterhin beide Zeiträume

#### Scenario: Temperatur ohne Zeiträume
- **WHEN** die Number eines Thermostats ohne Zeiträume auf 15 gesetzt wird
- **THEN** wird nichts an die Box gesendet, die Number zeigt 15, und der nächste Urlaub ohne Temperaturangabe nutzt 15 °C

#### Scenario: Fehlende Rechte
- **WHEN** die Box das Schreiben mangels Rechten ablehnt
- **THEN** weist die Meldung auf das Recht *FRITZ!Box Einstellungen* hin

#### Scenario: Zeiträume wurden in der Fritzbox gelöscht
- **WHEN** die letzte Abfrage noch einen Zeitraum mit 16 °C enthält, er in der Fritzbox gelöscht wurde und die Number auf 18 gesetzt wird
- **THEN** zeigt die Number 18
