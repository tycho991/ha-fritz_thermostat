# Spec Delta

## MODIFIED Requirements

### Requirement: Attribute des Binary Sensors
Der Binary Sensor MUST die Zeiträume des Thermostats als Attribut `periods` bereitstellen: eine nach Beginn sortierte Liste mit `start` und `end`, jeweils Datum und Uhrzeit mit Zeitzone im zugeordneten Jahr. Das Attribut `temperature` MUST die auf der Box hinterlegte Urlaubstemperatur in °C enthalten oder leer sein, wenn keine hinterlegt ist. Wurde die Konfiguration des Thermostats nie oder seit mehr als 25 Minuten nicht mehr gelesen, MUST beide Attribute leer (`null`) sein; bis dahin bleibt der letzte Stand.

#### Scenario: Geplanter Urlaub
- **WHEN** das Thermostat einen Zeitraum vom 20. Dezember 2026 08:00 bis 4. Januar 2027 00:00 mit 16 °C hat
- **THEN** enthält `periods` den Eintrag `start` 2026-12-20T08:00:00+01:00 und `end` 2027-01-04T00:00:00+01:00, und `temperature` ist 16

#### Scenario: Keine Zeiträume
- **WHEN** das Thermostat keine Zeiträume hat
- **THEN** ist `periods` eine leere Liste und `temperature` leer

#### Scenario: Thermostat nicht mehr lesbar
- **WHEN** die Konfiguration eines Thermostats mit einem Urlaub seit mehr als 25 Minuten nicht gelesen werden konnte
- **THEN** sind `periods` und `temperature` leer (`null`)
