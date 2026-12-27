# Spec Delta

## MODIFIED Requirements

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
