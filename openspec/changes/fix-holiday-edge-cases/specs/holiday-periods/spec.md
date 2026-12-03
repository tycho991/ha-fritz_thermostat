# Spec Delta

## MODIFIED Requirements

### Requirement: Zeiträume löschen
Die Aktion `clear_holidays` MUST ohne weitere Angabe alle Zeiträume der Ziel-Thermostate löschen. Mit einem Datum `start` MUST sie nur Zeiträume löschen, die an diesem Tag beginnen, mit Datum und Uhrzeit nur den Zeitraum mit genau diesem Beginn. Hat keines der Ziele einen solchen Zeitraum, MUST die Aktion mit einer Meldung abgelehnt werden.

#### Scenario: Alle löschen
- **WHEN** `clear_holidays` ohne `start` aufgerufen wird
- **THEN** hat jedes Ziel-Thermostat danach keinen Zeitraum mehr

#### Scenario: Einen Zeitraum löschen
- **WHEN** ein Thermostat Zeiträume ab 20. Dezember und ab 10. Februar hat und `clear_holidays` mit `start` 10. Februar aufgerufen wird
- **THEN** bleibt nur der Zeitraum ab 20. Dezember

#### Scenario: Genauer Beginn
- **WHEN** ein Thermostat Zeiträume am 20. Dezember 08:00–12:00 und vom 20. Dezember 18:00 bis 3. Januar 00:00 hat und `clear_holidays` mit `start` 20. Dezember 08:00 aufgerufen wird
- **THEN** bleibt der Zeitraum ab 20. Dezember 18:00

#### Scenario: Nur beendete Zeiträume
- **WHEN** ein Thermostat nur einen schon beendeten Zeitraum hat und `clear_holidays` ohne `start` aufgerufen wird
- **THEN** hat das Thermostat danach keinen Zeitraum mehr

#### Scenario: Kein passender Zeitraum
- **WHEN** `clear_holidays` mit einem `start` aufgerufen wird, an dem bei keinem Ziel ein Zeitraum beginnt
- **THEN** wird die Aktion mit einer Meldung abgelehnt, die das Datum nennt

### Requirement: Regelprüfung vor dem Senden
Die Integration MUST die neue Liste jedes Thermostats vor dem Senden gegen die Regeln der API prüfen und bei einem Verstoß ohne Anfrage an die Box mit einer Meldung abbrechen, die Thermostat und Regel nennt.

#### Scenario: Fünfter Zeitraum
- **WHEN** ein Thermostat bereits 4 Zeiträume hat und ein weiterer hinzukommen soll
- **THEN** wird die Aktion mit dem Hinweis auf höchstens 4 Zeiträume abgelehnt

#### Scenario: Überschneidung
- **WHEN** der neue Zeitraum vor dem Ende eines vorhandenen beginnt und nach dessen Beginn endet
- **THEN** wird die Aktion mit einer Meldung zur Überschneidung abgelehnt

#### Scenario: Aneinandergrenzende Zeiträume
- **WHEN** der neue Zeitraum am 4. Januar 00:00 beginnt und ein vorhandener am 4. Januar 00:00 endet
- **THEN** wird der Zeitraum hinzugefügt

#### Scenario: Überschneidung mit dem Sommerzeitraum
- **WHEN** am Thermostat ein aktiver Sommerzeitraum mit `startTime` 218880 und `endTime` 349920 (1. Juni bis 31. August 00:00) hinterlegt ist und ein Urlaub vom 25. August bis 5. September gesetzt wird
- **THEN** wird die Aktion mit einer Meldung zum Sommerzeitraum abgelehnt

#### Scenario: Ende nicht in der Zukunft
- **WHEN** das Ende nicht nach dem Beginn oder nicht nach dem aktuellen Zeitpunkt liegt, oder keine volle Stunde ist
- **THEN** wird die Aktion abgelehnt

#### Scenario: Zeitraum zu lang
- **WHEN** der Zeitraum ein Jahr oder länger dauert oder mehr als ein Jahr in der Zukunft endet
- **THEN** wird die Aktion abgelehnt, weil die Box Zeiträume ohne Jahreszahl speichert

#### Scenario: Zeitraum würde sofort gelten
- **WHEN** am 2. Dezember 2026 um 12:00 ein Zeitraum vom 1. bis 10. Dezember 2027 gesetzt wird
- **THEN** wird die Aktion abgelehnt, weil die Box ihn schon im Dezember 2026 ausführen würde

#### Scenario: Temperatur außerhalb der Grenzen
- **WHEN** eine Temperatur unter 8 °C, über 28 °C oder nicht in 0,5er-Schritten angegeben wird
- **THEN** wird die Aktion abgelehnt

## ADDED Requirements

### Requirement: Beendete Zeiträume beim Schreiben
Schreibt eine Urlaubsaktion die Zeiträume eines Thermostats, MUST sie schon beendete Zeiträume dabei weglassen. Beendete Zeiträume MUST weder für die Höchstzahl noch für Überschneidungen zählen. Allein wegen eines beendeten Zeitraums MUST `end_absence` nichts schreiben.

#### Scenario: Vier Zeiträume, einer beendet
- **WHEN** ein Thermostat vier Zeiträume hat, der erste um 18:00 endete und um 18:05 ein weiterer Urlaub gesetzt wird
- **THEN** hat das Thermostat danach die drei übrigen und den neuen Zeitraum

#### Scenario: Gleiche Kalendertage wie ein beendeter
- **WHEN** ein beendeter Zeitraum noch auf der Box steht und ein neuer für dieselben Kalendertage im nächsten Jahr gesetzt wird, dessen Ende höchstens ein Jahr entfernt ist
- **THEN** wird der neue Zeitraum angenommen und mit dem neuen Jahr gemerkt

#### Scenario: Abwesenheit beenden ohne laufenden Zeitraum
- **WHEN** nur ein beendeter Zeitraum auf der Box steht und `end_absence` aufgerufen wird
- **THEN** wird nichts an die Box gesendet
