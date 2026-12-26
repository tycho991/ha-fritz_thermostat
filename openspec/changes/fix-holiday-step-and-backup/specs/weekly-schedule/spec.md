# Spec Delta

## MODIFIED Requirements

### Requirement: Sicherung des vorherigen Plans
Vor dem Schreiben MUST die Integration den bisherigen Plan jedes Ziel-Thermostats lesen, im Log auf Stufe INFO festhalten und als Antwortdaten von `set_schedule` zurückgeben (gleiches Format wie `get_schedule`). Scheitert das Schreiben auf ein Thermostat, MUST sein bisheriger Plan unter `failed.<device_id>.previous` stehen, und das Log MUST die bisherigen Pläne des Aufrufs als Warnung enthalten. Ist der bisherige Plan nicht lesbar, MUST für dieses Thermostat nichts geschrieben werden.

#### Scenario: Alter Plan in der Antwort
- **WHEN** `set_schedule` mit Antwort aufgerufen wird
- **THEN** enthält die Antwort unter `previous.<device_id>` den Plan vor der Änderung

#### Scenario: Alter Plan zurückspielen
- **WHEN** der `schedule` aus `previous.<device_id>` erneut an `set_schedule` übergeben wird
- **THEN** ist der ursprüngliche Plan wiederhergestellt

#### Scenario: Sicherung bei Teilfehler
- **WHEN** `set_schedule` mit Antwort für zwei Thermostate aufgerufen wird und das Schreiben auf eines scheitert
- **THEN** enthält die Antwort den alten Plan des beschriebenen unter `previous` und das gescheiterte unter `failed`

#### Scenario: Box übernimmt den Plan, antwortet aber nicht
- **WHEN** `set_schedule` mit Antwort zwei Thermostate als Ziel hat und die Antwort der Box beim ersten ausbleibt
- **THEN** steht der alte Plan des ersten unter `failed.<device_id>.previous` und als Warnung im Log
