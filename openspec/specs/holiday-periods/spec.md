# holiday-periods Specification

## Purpose

Erlaubt es, die auf der Fritzbox gespeicherten Urlaubszeiträume eines FRITZ!DECT-Heizkörperreglers aus Home Assistant zu setzen, zu verlängern, zu beenden und zu löschen. Die Zeiträume laufen auf der Box auch ohne Home Assistant; beendete Zeiträume räumt die Integration selbst ab, damit sie im nächsten Jahr nicht erneut greifen.

## Requirements

### Requirement: Urlaubszeiten ohne Jahreszahl
Die Integration MUST Datum und Uhrzeit in der Zeitzone von Home Assistant in Minuten seit 1. Januar 00:00 umrechnen und zurück, wobei der 29. Februar immer mitzählt, auch in Nicht-Schaltjahren. Ein Zeitraum MUST genau von seinem Beginn bis zu seinem Ende gelten, beide stundengenau. Liegt der Beginn in Jahresminuten nach dem Ende, MUST er als Zeitraum über den Jahreswechsel gelten.

#### Scenario: Zeitraum über den Jahreswechsel
- **WHEN** ein Zeitraum vom 20. Dezember 08:00 bis 4. Januar 00:00 gesetzt wird
- **THEN** sendet die Integration `startTime` 510240 und `endTime` 4320

#### Scenario: Datum nach dem 28. Februar in einem Nicht-Schaltjahr
- **WHEN** ein Zeitraum am 1. März 2027 um 00:00 beginnt
- **THEN** sendet die Integration `startTime` 86400

#### Scenario: Ende ist eine genaue Uhrzeit
- **WHEN** die Box einen Zeitraum mit `startTime` 480540 und `endTime` 480600 meldet
- **THEN** gilt er am 29. November von 17:00 bis 18:00

### Requirement: Jahreszuordnung der Zeiträume
Die Integration MUST jedem Zeitraum auf der Box ein konkretes Jahr zuordnen und diese Zuordnung über Neustarts behalten. Zeiträume, die sie selbst schreibt, MUST die angegebenen Daten behalten. Einem Zeitraum, den sie zum ersten Mal sieht, MUST sie das laufende Vorkommen zuordnen, sonst das nächste, dessen Ende nicht in der Vergangenheit liegt.

#### Scenario: Eigener Zeitraum
- **WHEN** die Integration am 1. Dezember 2026 einen Zeitraum vom 20. Dezember 2026 08:00 bis 4. Januar 2027 00:00 schreibt
- **THEN** gilt er als Zeitraum vom 20. Dezember 2026 08:00 bis 4. Januar 2027 00:00

#### Scenario: Fremder Zeitraum in der Zukunft
- **WHEN** am 29. November 2026 in der Fritzbox-Oberfläche ein Zeitraum vom 10. Februar 00:00 bis 13. Februar 00:00 angelegt wird
- **THEN** ordnet die Integration ihn dem 10. bis 13. Februar 2027 zu

#### Scenario: Fremder Zeitraum läuft gerade
- **WHEN** die Integration am 29. November 2026 zum ersten Mal einen Zeitraum vom 25. November bis 3. Dezember sieht
- **THEN** ordnet sie ihn dem 25. November bis 3. Dezember 2026 zu

### Requirement: Urlaub hinzufügen
Die Aktion `set_holiday` MUST einen Zeitraum mit Beginn, Ende und optional einer Temperatur zu den vorhandenen Zeiträumen jedes Ziel-Thermostats hinzufügen. Beginn und Ende MUST als Datum mit Uhrzeit angegeben werden können; ein Ende als reines Datum MUST bis zum Ende dieses Tages gelten. Vorhandene Zeiträume MUST erhalten bleiben.

#### Scenario: Zeitraum zu bestehendem hinzufügen
- **WHEN** ein Thermostat einen Zeitraum im Februar hat und `set_holiday` mit Beginn 20. Dezember 08:00 und Ende 4. Januar 00:00 aufgerufen wird
- **THEN** hat das Thermostat danach beide Zeiträume

#### Scenario: Ende als Datum
- **WHEN** `set_holiday` mit Beginn 20. Dezember 08:00 und Ende `2027-01-03` aufgerufen wird
- **THEN** gilt der Zeitraum bis 4. Januar 2027 00:00

#### Scenario: Beginn ist keine volle Stunde
- **WHEN** der Beginn 20. Dezember 08:30 ist
- **THEN** wird die Aktion mit dem Hinweis auf die volle Stunde abgelehnt, und es wird nichts gesendet

### Requirement: Abwesenheit starten
Die Aktion `start_absence` MUST einen Zeitraum von der aktuellen vollen Stunde bis `until` setzen; `until` ist ein Datum mit Uhrzeit oder ein reines Datum, das bis zum Ende dieses Tages gilt. Läuft am Thermostat bereits ein Zeitraum, MUST sie stattdessen dessen Ende auf `until` setzen. Ein `until`, das nicht in der Zukunft liegt, MUST abgelehnt werden.

#### Scenario: Abwesend ab jetzt
- **WHEN** `start_absence` am 29. November 2026 um 14:20 mit `until` `2026-12-28` aufgerufen wird
- **THEN** hat das Thermostat einen Zeitraum vom 29. November 14:00 bis 29. Dezember 00:00

#### Scenario: Abwesend bis zu einer Uhrzeit
- **WHEN** `start_absence` um 09:10 mit `until` heute 18:00 aufgerufen wird
- **THEN** gilt der Zeitraum von heute 09:00 bis 18:00

#### Scenario: Laufender Urlaub wird verlängert
- **WHEN** ein Zeitraum vom 25. November bis 3. Dezember 00:00 läuft und `start_absence` mit `until` `2026-12-06` aufgerufen wird
- **THEN** läuft derselbe Zeitraum vom 25. November bis 7. Dezember 00:00, und es kommt kein weiterer hinzu

### Requirement: Abwesenheit beenden
Die Aktion `end_absence` MUST den gerade laufenden Zeitraum jedes Ziel-Thermostats entfernen und alle anderen Zeiträume behalten. Hat ein Thermostat keinen laufenden Zeitraum, MUST für dieses Thermostat nichts geschrieben werden, ohne Fehler.

#### Scenario: Frühere Rückkehr
- **WHEN** ein Zeitraum bis 29. Dezember 00:00 läuft, ein weiterer im Februar geplant ist und `end_absence` aufgerufen wird
- **THEN** bleibt nur der Zeitraum im Februar

#### Scenario: Nichts läuft
- **WHEN** kein Zeitraum läuft und `end_absence` aufgerufen wird
- **THEN** wird nichts an die Box gesendet, und die Aktion meldet keinen Fehler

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

### Requirement: Urlaubstemperatur in den Aktionen
Gibt eine Aktion eine Temperatur an, MUST sie als gemeinsame Urlaubstemperatur aller Zeiträume des Thermostats gesendet werden. Ohne Angabe MUST die auf der Box hinterlegte Temperatur bleiben; hat die Box keine, MUST die zuletzt bekannte Urlaubstemperatur des Thermostats gesendet werden. Ist keine bekannt, MUST eine Aktion, die einen Zeitraum hinzufügt, abgelehnt werden.

#### Scenario: Erster Urlaub ohne Temperatur
- **WHEN** für ein Thermostat nie eine Urlaubstemperatur bekannt war und `start_absence` ohne `temperature` aufgerufen wird
- **THEN** wird die Aktion mit einer Meldung abgelehnt, die das Thermostat nennt und eine Temperatur verlangt

#### Scenario: Temperatur aus dem letzten Urlaub
- **WHEN** ein früherer Urlaub mit 16 °C gelöscht wurde, die Box deshalb keine Temperatur mehr hat und `start_absence` ohne `temperature` aufgerufen wird
- **THEN** sendet die Integration den neuen Zeitraum mit 16 °C

#### Scenario: Temperatur gilt für alle Zeiträume
- **WHEN** `set_holiday` mit `temperature` 15 aufgerufen wird
- **THEN** ist die Urlaubstemperatur des Thermostats danach 15 °C, auch für die schon vorhandenen Zeiträume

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

### Requirement: Mehrere Ziele
Die Aktionen MUST dieselbe Änderung auf jedes Ziel-Thermostat anwenden und dabei dessen eigene vorhandene Zeiträume berücksichtigen. Besteht die neue Liste eines Thermostats die Regelprüfung nicht, MUST auf keines der Ziele geschrieben werden.

#### Scenario: Ein Thermostat verletzt eine Regel
- **WHEN** `set_holiday` zwei Thermostate als Ziel hat und eines davon bereits 4 Zeiträume hat
- **THEN** wird die Aktion abgelehnt, die Meldung nennt dieses Thermostat, und auf keines wird geschrieben

### Requirement: Zielauswahl der Urlaubsaktionen
Alle Urlaubsaktionen MUST Thermostate über Gerät, Bereich oder eine Entität der Integration als Ziel annehmen und wie die Wochenplan-Aktionen auf die zugehörigen Heizkörperregler auflösen. Ziele ohne solchen Regler MUST zu einer Ablehnung führen.

#### Scenario: Ziel über Bereich
- **WHEN** `start_absence` den Bereich `wohnung` mit zwei Heizkörperreglern als Ziel hat
- **THEN** wirkt die Aktion auf beide Regler

#### Scenario: Kein Thermostat im Ziel
- **WHEN** das Ziel keinen Heizkörperregler der Integration enthält
- **THEN** wird die Aktion mit einer Meldung abgelehnt

### Requirement: Andere Einstellungen bleiben unverändert
Beim Schreiben von Urlaubszeiträumen MUST die Integration nur die Urlaubszeiträume und die Urlaubstemperatur senden. Wochenplan, Timer-Modus, Komfort-, Eco-Temperatur und Sommerzeitraum MUST unverändert bleiben.

#### Scenario: Wochenplan bleibt
- **WHEN** `set_holiday` auf ein Thermostat mit aktivem Wochenplan geschrieben wird
- **THEN** sind Wochenplan, Komfort- und Eco-Temperatur danach dieselben wie vorher

### Requirement: Beendete Zeiträume werden gelöscht
Die Integration MUST Zeiträume, deren zugeordnetes Ende vorbei ist, selbst von der Box löschen, spätestens bei der ersten Abfrage der Unit-Konfiguration nach dem Ende, auch wenn Home Assistant während des Endes nicht lief. Andere Zeiträume MUST erhalten bleiben. Schlägt das Löschen fehl, MUST es bei der nächsten Abfrage erneut versucht werden.

#### Scenario: Urlaub ist vorbei
- **WHEN** ein Zeitraum am 4. Januar 2027 00:00 endet und die Unit-Konfiguration am 4. Januar 2027 um 00:10 abgefragt wird
- **THEN** löscht die Integration diesen Zeitraum von der Box und behält die übrigen

#### Scenario: Home Assistant war während des Endes aus
- **WHEN** Home Assistant vom 2. bis 5. Januar 2027 nicht lief und danach wieder startet
- **THEN** wird der am 4. Januar beendete Zeitraum bei der ersten Abfrage nach dem Start gelöscht

#### Scenario: Löschen scheitert
- **WHEN** die Box beim Löschen einen Fehler meldet
- **THEN** wird der Fehler protokolliert, und die nächste Abfrage versucht es erneut

### Requirement: Fehlermeldungen der Urlaubsaktionen
Lehnt die Box eine Anfrage ab, MUST die Aktion mit einer Meldung scheitern, die die betroffenen Thermostate und die Fehlermeldung der Box nennt. Fehlt das Recht *FRITZ!Box Einstellungen*, MUST die Meldung auf dieses Recht hinweisen.

#### Scenario: Fehlende Rechte
- **WHEN** die Box das Schreiben mangels Rechten ablehnt
- **THEN** nennt die Meldung das Thermostat und das Recht *FRITZ!Box Einstellungen*

#### Scenario: Box lehnt ab
- **WHEN** die Box mit HTTP 400 und einer Fehlermeldung antwortet
- **THEN** nennt die Meldung das Thermostat und die Fehlermeldung der Box

### Requirement: Aktualität nach den Urlaubsaktionen
Nach jeder Urlaubsaktion MUST die Integration die Unit-Konfiguration und die Übersicht der betroffenen Thermostate sofort neu laden, damit die Entitäten den neuen Stand zeigen, ohne auf die nächste regelmäßige Abfrage zu warten.

#### Scenario: Entitäten zeigen den neuen Stand
- **WHEN** `start_absence` erfolgreich war
- **THEN** zeigen die Entitäten des Thermostats den neuen Zeitraum, bevor die Aktion zurückkehrt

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
