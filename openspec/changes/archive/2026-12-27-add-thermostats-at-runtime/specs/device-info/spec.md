# Spec Delta

## ADDED Requirements

### Requirement: Später gemeldete Regler
Meldet die Box nach der Einrichtung einen weiteren Heizkörperregler, MUST die Integration mit der nächsten Abfrage der Übersicht sein Gerät mit allen Entitäten anlegen und Zeitplan und Geräteangaben sofort laden, ohne dass der Nutzer sie neu lädt.

#### Scenario: Neuer Regler
- **WHEN** ein weiterer Regler an der Box angemeldet wird, während Home Assistant läuft
- **THEN** hat er nach der nächsten Abfrage ein Gerät mit allen Entitäten

#### Scenario: Gelöscht und wieder gekoppelt
- **WHEN** ein Regler von der Box entfernt, sein Gerät in Home Assistant gelöscht und er später wieder angemeldet wird
- **THEN** hat er nach der nächsten Abfrage wieder ein Gerät mit allen Entitäten

#### Scenario: Leere Liste beim Start
- **WHEN** die Box beim Start von Home Assistant keine Regler meldet und kurz darauf alle
- **THEN** erhalten alle ihre Entitäten ohne Neuladen
