# Spec Delta

## ADDED Requirements

### Requirement: Grund bei Zeitüberschreitung der Anmeldung
Antwortet die Box bei der Anmeldung nicht rechtzeitig, MUST die Meldung das nennen.

#### Scenario: Keine Antwort
- **WHEN** die Anmeldung in eine Zeitüberschreitung läuft
- **THEN** steht in Log und Meldung, dass keine Antwort kam
