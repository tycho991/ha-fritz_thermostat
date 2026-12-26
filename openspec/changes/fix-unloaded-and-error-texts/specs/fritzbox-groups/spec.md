# Spec Delta

## ADDED Requirements

### Requirement: Nicht geladene Integration
Ist der Config-Entry nicht geladen, MUST die Integration das Löschen eines Geräts ablehnen und in den Diagnosedaten den geschwärzten Eintrag liefern.

#### Scenario: Box beim Start nicht erreichbar
- **WHEN** der Nutzer in diesem Zustand Diagnosedaten lädt oder ein Gerät löscht
- **THEN** erhält er die Daten des Eintrags ohne Zugangsdaten, und das Gerät bleibt
