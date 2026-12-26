# Spec Delta

## ADDED Requirements

### Requirement: Unbekannte Urlaubszeiträume
Sind die Zeiträume eines Thermostats unbekannt, MUST die Karte „nicht verfügbar“ anzeigen und nicht, dass kein Urlaub geplant ist.

#### Scenario: Zeiträume unbekannt
- **WHEN** das Attribut `periods` des Binary Sensors leer (`null`) ist
- **THEN** zeigen Urlaubs-Chip und Urlaubsliste „nicht verfügbar“
