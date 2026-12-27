# Spec Delta

## ADDED Requirements

### Requirement: Nicht erreichbare Ziele
Ein als Gerät oder Entität genanntes Thermostat, das die Box nicht meldet oder dessen Config-Entry nicht geladen ist, MUST eine Aktion wie ein gescheitertes Ziel nennen. Ist es nur über Bereich oder Label erfasst, MUST die Integration es überspringen und im Log nennen. Das gilt für die Aktionen für Wochenplan und Urlaub.

#### Scenario: Genanntes Thermostat fehlt
- **WHEN** `set_schedule` zwei genannte Thermostate hat und die Box eines nicht mehr meldet
- **THEN** wird das andere geschrieben, und die Meldung nennt das fehlende

#### Scenario: Verwaistes Gerät im Bereich
- **WHEN** ein Bereich neben einem Regler ein Gerät eines nicht mehr gemeldeten Reglers enthält
- **THEN** gelingt die Aktion für den Bereich

### Requirement: Neuladen nach gescheitertem Schreiben
Nach jedem versuchten Schreiben eines Zeitplans oder Urlaubs MUST die Integration den Stand neu laden, auch wenn das Schreiben scheitert.

#### Scenario: Antwort bleibt aus
- **WHEN** die Box eine Änderung übernimmt, aber nicht rechtzeitig antwortet
- **THEN** zeigen die Entitäten nach der Fehlermeldung den neuen Stand
