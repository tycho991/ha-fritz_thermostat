# Spec Delta

## MODIFIED Requirements

### Requirement: Wochenplan lesen
Die Aktion `get_schedule` MUST für jeden Ziel-Thermostat den aktuellen Stand direkt von der Box lesen und als Antwortdaten liefern: je Gerät Name, Aktiv-Status des Zeitplans (`enabled`) und Plan im Tagesformat. Das Ausgabeformat MUST ohne Änderung als Eingabe für `set_schedule` taugen. Ist nur ein Teil der Ziele lesbar, MUST die Antwort diese liefern und die übrigen unter `failed.<device_id>` mit `name` und `error` nennen.

#### Scenario: Plan eines Thermostats abfragen
- **WHEN** `get_schedule` mit dem Bad-Thermostat als Ziel aufgerufen wird
- **THEN** enthält die Antwort unter `thermostats.<device_id>` die Felder `name`, `enabled` und `schedule` mit allen sieben Wochentagen

#### Scenario: Zeitplan auf der Box deaktiviert
- **WHEN** `timerMode` des Thermostats `disabled` ist
- **THEN** ist `enabled` `false` und `schedule` gibt die auf der Box gespeicherten Einträge wieder, soweit vorhanden

#### Scenario: Plan auf ein anderes Thermostat kopieren
- **WHEN** der `schedule` aus der Antwort von `get_schedule` unverändert an `set_schedule` für ein anderes Thermostat übergeben wird
- **THEN** hat das andere Thermostat danach denselben Wochenplan

#### Scenario: Ein Thermostat von mehreren nicht lesbar
- **WHEN** `get_schedule` zwei Thermostate als Ziel hat und eines nicht antwortet
- **THEN** enthält die Antwort den Plan des anderen unter `thermostats` und das nicht lesbare unter `failed`

#### Scenario: Kein Thermostat lesbar
- **WHEN** keines der Ziele gelesen werden kann
- **THEN** schlägt die Aktion mit einer Meldung fehl, die die Thermostate nennt

### Requirement: Sicherung des vorherigen Plans
Vor dem Schreiben MUST die Integration den bisherigen Plan jedes Ziel-Thermostats lesen, im Log auf Stufe INFO festhalten und als Antwortdaten von `set_schedule` zurückgeben (gleiches Format wie `get_schedule`). Ist der bisherige Plan nicht lesbar, MUST für dieses Thermostat nichts geschrieben werden.

#### Scenario: Alter Plan in der Antwort
- **WHEN** `set_schedule` mit Antwort aufgerufen wird
- **THEN** enthält die Antwort unter `previous.<device_id>` den Plan vor der Änderung

#### Scenario: Alter Plan zurückspielen
- **WHEN** der `schedule` aus `previous.<device_id>` erneut an `set_schedule` übergeben wird
- **THEN** ist der ursprüngliche Plan wiederhergestellt

#### Scenario: Sicherung bei Teilfehler
- **WHEN** `set_schedule` mit Antwort für zwei Thermostate aufgerufen wird und das Schreiben auf eines scheitert
- **THEN** enthält die Antwort den alten Plan des beschriebenen unter `previous` und das gescheiterte unter `failed`

### Requirement: Fehlermeldungen
Fehler der Box MUST als lesbare Meldung in Home Assistant erscheinen, nicht nur im Log. Bei mehreren Zielen MUST ein Fehler an einem Thermostat die übrigen nicht verhindern; die Meldung MUST die betroffenen Thermostate nennen. Ist eine Antwort angefordert und mindestens ein Ziel gelungen, MUST die Antwort die gescheiterten unter `failed` nennen, statt die Aktion scheitern zu lassen.

#### Scenario: Box lehnt Plan ab
- **WHEN** die Box auf das Schreiben mit HTTP 400 antwortet
- **THEN** schlägt die Aktion mit einer Meldung fehl, die den Thermostat und den Fehlertext der Box enthält

#### Scenario: Fehlende Rechte
- **WHEN** die Box das Schreiben mit HTTP 401 oder 403 ablehnt, auch nach erneutem Login
- **THEN** schlägt die Aktion mit dem Hinweis auf das Recht *FRITZ!Box Einstellungen* fehl

#### Scenario: Ein Ziel von mehreren scheitert
- **WHEN** `set_schedule` ohne Antwort zwei Thermostate als Ziel hat und das Schreiben auf eines scheitert
- **THEN** ist der Plan auf dem anderen geschrieben und die Fehlermeldung nennt nur das gescheiterte

## ADDED Requirements

### Requirement: Kein verschränktes Schreiben des Timers
`set_schedule` und der Schalter *Zeitplan aktiv* MUST je Config-Entry das Lesen und das folgende Schreiben eines Timers abschließen, bevor ein anderer Aufruf den Timer liest, sodass keiner einen Stand zurückschreibt, den der andere gerade ersetzt.

#### Scenario: Plan speichern während des Einschaltens
- **WHEN** der Schalter eingeschaltet wird und, während er den Timer liest, `set_schedule` einen neuen Plan schreibt
- **THEN** ist danach der neue Plan auf der Box
