# holiday-entities Specification

## Purpose

Macht den Urlaub eines FRITZ!DECT-Heizkörperreglers in Home Assistant sichtbar und einstellbar: ein Binary Sensor zeigt, ob gerade Urlaub läuft und welche Zeiträume geplant sind, eine Number stellt die gemeinsame Urlaubstemperatur ein.

## Requirements

### Requirement: Binary Sensor Urlaub aktiv je Thermostat
Die Integration MUST für jeden Heizkörperregler einen Binary Sensor *Urlaub aktiv* anlegen, der zum selben Gerät gehört wie die übrigen Entitäten des Thermostats. Sein Zustand MUST dem Wert `isHolidayActive` der Box entsprechen. Meldet die Box diesen Wert nicht, MUST der Zustand unbekannt sein.

#### Scenario: Urlaub läuft
- **WHEN** die Box für das Thermostat `isHolidayActive: true` meldet
- **THEN** ist der Binary Sensor an

#### Scenario: Kein Urlaub
- **WHEN** die Box `isHolidayActive: false` meldet
- **THEN** ist der Binary Sensor aus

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

### Requirement: Aktualität des Binary Sensors
Der Zustand MUST mit der regelmäßigen Abfrage der Übersicht aktualisiert werden, die Attribute mit der Abfrage der Unit-Konfiguration. Nach einer Urlaubsaktion MUST beides sofort aktualisiert werden.

#### Scenario: Urlaub beginnt ohne Aktion
- **WHEN** ein geplanter Zeitraum beginnt und die Box danach `isHolidayActive: true` meldet
- **THEN** ist der Binary Sensor nach der nächsten Abfrage der Übersicht an

### Requirement: Number Urlaubstemperatur je Thermostat
Die Integration MUST für jeden Heizkörperregler eine Number *Urlaubstemperatur* als Konfigurations-Entität anlegen, mit 8–28 °C in 0,5er-Schritten. Ihr Wert MUST die auf der Box hinterlegte Urlaubstemperatur sein, sonst die zuletzt bekannte Urlaubstemperatur des Thermostats. Ist keine bekannt, MUST der Wert unbekannt sein.

#### Scenario: Temperatur hinterlegt
- **WHEN** die Box für das Thermostat die Urlaubstemperatur 16 °C meldet
- **THEN** ist der Wert der Number 16

#### Scenario: Box hat nach dem Urlaub keine Temperatur mehr
- **WHEN** ein Urlaub mit 16 °C gelöscht wurde und die Box die Urlaubstemperatur mit `mode: unknown` meldet
- **THEN** ist der Wert der Number weiterhin 16

#### Scenario: Nie eine Temperatur bekannt
- **WHEN** die Box `mode: unknown` meldet und für das Thermostat nie eine Urlaubstemperatur bekannt war
- **THEN** ist der Wert der Number unbekannt

### Requirement: Urlaubstemperatur einstellen
Wird die Number gesetzt, MUST die Integration den Wert auf 0,5 °C runden und die Temperatur als zuletzt bekannte Urlaubstemperatur merken und, wenn das Thermostat Zeiträume hat, an die Box senden, ohne die Zeiträume zu ändern. Ohne Zeiträume MUST nichts gesendet werden, weil die Box die Temperatur dann nicht speichert. Danach MUST der neue Wert sofort angezeigt werden. Lehnt die Box ab, MUST eine Meldung mit Thermostat und Fehler erscheinen und der alte Wert bleiben.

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

#### Scenario: Wert zwischen den Schritten
- **WHEN** die Number auf 16,3 gesetzt wird
- **THEN** zeigt sie 16,5, und Urlaubsaktionen ohne Temperaturangabe nutzen 16,5 °C

### Requirement: Urlaub in den Diagnostics
Die Diagnostics MUST je Thermostat die Urlaubszeiträume, wie die Box sie meldet, die gemerkte Jahreszuordnung und die zuletzt bekannte Urlaubstemperatur enthalten.

#### Scenario: Diagnostics herunterladen
- **WHEN** die Diagnostics eines Config-Entry mit einem geplanten Urlaub heruntergeladen werden
- **THEN** enthalten sie den Zeitraum in Jahresminuten und mit zugeordneten Daten
