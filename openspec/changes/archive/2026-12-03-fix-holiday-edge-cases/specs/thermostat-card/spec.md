# Spec Delta

## MODIFIED Requirements

### Requirement: Urlaub entfernen
Jeder Zeitraum der Liste MUST sich entfernen lassen. Die Karte MUST dafür `clear_holidays` mit Datum und Uhrzeit seines Beginns für den gewählten Raum aufrufen, nach einer Bestätigung in der Karte. Andere Zeiträume MUST erhalten bleiben, auch wenn sie am selben Tag beginnen.

#### Scenario: Zeitraum entfernen
- **WHEN** beim Zeitraum ab 20.12. 08:00 „Entfernen“ gewählt und bestätigt wird
- **THEN** ruft die Karte `clear_holidays` mit `start: 2026-12-20 08:00:00` für den Raum auf

#### Scenario: Zwei Zeiträume am selben Tag
- **WHEN** Zeiträume am 20.12. 08:00–12:00 und vom 20.12. 18:00 bis 03.01. 00:00 bestehen und nur der erste entfernt wird
- **THEN** bleibt der Zeitraum ab 20.12. 18:00 in der Liste
