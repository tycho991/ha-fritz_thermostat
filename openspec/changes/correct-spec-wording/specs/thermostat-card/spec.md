# Spec Delta

## MODIFIED Requirements

### Requirement: Unbekannte Urlaubszeiträume
Sind die Zeiträume eines Thermostats unbekannt, MUST die Karte „nicht verfügbar“ anzeigen und nicht, dass kein Urlaub geplant ist. Meldet die Box, dass ein Urlaub läuft, MUST der Chip das zeigen.

#### Scenario: Zeiträume unbekannt
- **WHEN** das Attribut `periods` des Binary Sensors leer (`null`) ist
- **THEN** zeigt die Urlaubsliste „nicht verfügbar“, ebenso der Urlaubs-Chip, solange kein Urlaub läuft
