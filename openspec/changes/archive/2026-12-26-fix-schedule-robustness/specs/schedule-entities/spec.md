# Spec Delta

## ADDED Requirements

### Requirement: Unerwartete Einträge im Timer
Liefert die Box im Wochenplan Einträge, die kein Objekt sind oder keine ganzzahlige `time` haben, MUST die Integration sie beim Lesen ignorieren und Sensor sowie `get_schedule` aus den übrigen Einträgen bilden.

#### Scenario: Eintrag ohne Zeit
- **WHEN** die Liste comfort@360, reduced@480 und einen Eintrag ohne `time` enthält
- **THEN** zeigt der Sensor den Plan `monday: ["06:00-08:00"]` und bleibt verfügbar
