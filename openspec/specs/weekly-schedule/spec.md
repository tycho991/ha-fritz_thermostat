# weekly-schedule Specification

## Purpose

Erlaubt es, den auf der Fritzbox gespeicherten Wochenplan eines FRITZ!DECT-Heizkörperreglers aus Home Assistant zu lesen und vollständig zu ersetzen. Der Plan bleibt auf der Box und läuft ohne Home Assistant weiter.

## Requirements

### Requirement: Tagesformat für Wochenpläne
Die Integration MUST Wochenpläne nach außen als Komfort-Fenster je Wochentag darstellen (`monday` bis `sunday`, je eine Liste von `"HH:MM-HH:MM"`). Zeit außerhalb der Fenster ist Absenkung (Eco). Beim Lesen MUST jedes Fenster an Mitternacht geteilt werden, sodass jedes Fenster innerhalb seines Tages liegt; `24:00` ist als Ende erlaubt.

#### Scenario: Plan aus der Box wird in Tagesformat umgewandelt
- **WHEN** die Box die Einträge comfort@360, reduced@480, comfort@1800, reduced@1920 liefert
- **THEN** lautet der Plan `monday: ["06:00-08:00"]`, `tuesday: ["06:00-08:00"]` und alle anderen Tage `[]`

#### Scenario: Komfort über Mitternacht wird beim Lesen geteilt
- **WHEN** die Box die Einträge comfort@1320 (Mo 22:00) und reduced@1500 (Di 01:00) liefert
- **THEN** lautet der Plan `monday: ["22:00-24:00"]` und `tuesday: ["00:00-01:00"]`

#### Scenario: Komfort von Sonntag in den Montag
- **WHEN** die Box die Einträge reduced@360 (Mo 06:00) und comfort@9960 (So 22:00) liefert
- **THEN** lautet der Plan `sunday: ["22:00-24:00"]` und `monday: ["00:00-06:00"]`

#### Scenario: Dauerhaft Komfort
- **WHEN** die Box genau einen Eintrag comfort@0 liefert
- **THEN** enthält jeder Wochentag `["00:00-24:00"]`

### Requirement: Eingabe eines Wochenplans
Beim Schreiben MUST die Integration alle sieben Wochentage als Pflichtangabe verlangen (leere Liste = ganzer Tag Absenkung). Ein Fenster, dessen Ende vor dem Beginn liegt, MUST als Fenster in den Folgetag gelten (Sonntag → Montag). Fenster, die sich berühren, auch über Mitternacht, MUST zu einem Komfort-Zeitraum zusammengefasst werden.

#### Scenario: Fenster über Mitternacht als Eingabe
- **WHEN** der Plan `friday: ["22:00-01:00"]` enthält und alle übrigen Tage leer sind
- **THEN** sendet die Integration comfort@7080 (Fr 22:00) und reduced@7260 (Sa 01:00)

#### Scenario: Aneinandergrenzende Fenster werden zusammengefasst
- **WHEN** der Plan `sunday: ["20:00-24:00"]` und `monday: ["00:00-06:00"]` enthält
- **THEN** sendet die Integration genau einen Komfort-Zeitraum von So 20:00 bis Mo 06:00 (reduced@360, comfort@9840)

#### Scenario: Wochentag fehlt
- **WHEN** der Plan keinen Eintrag für `sunday` enthält
- **THEN** lehnt die Integration die Aktion mit einer Meldung ab, die den fehlenden Tag nennt, und sendet nichts

#### Scenario: Lesen und Schreiben sind verlustfrei
- **WHEN** ein von der Box gelesener Plan unverändert wieder geschrieben wird
- **THEN** sendet die Integration dieselbe Eintragsliste, die die Box geliefert hat

### Requirement: Regelprüfung vor dem Senden
Die Integration MUST jeden Plan vor dem Senden gegen die Regeln der FRITZ! Smart Home REST API prüfen und bei einem Verstoß ohne Anfrage an die Box mit einer verständlichen Meldung abbrechen, die Tag und Regel nennt.

#### Scenario: Zeit nicht im 15-Minuten-Raster
- **WHEN** ein Fenster `"06:10-08:00"` enthält
- **THEN** wird die Aktion mit dem Hinweis auf das 15-Minuten-Raster abgelehnt

#### Scenario: Zu viele Wechsel an einem Tag
- **WHEN** an einem Wochentag mehr als 4 Wechsel auf Komfort oder mehr als 4 Wechsel auf Absenkung liegen würden
- **THEN** wird die Aktion mit einer Meldung abgelehnt, die den Wochentag nennt

#### Scenario: Überlappende Fenster
- **WHEN** ein Tag `["06:00-09:00", "08:00-10:00"]` enthält
- **THEN** wird die Aktion mit einer Meldung zu überlappenden Fenstern abgelehnt

#### Scenario: Ungültiges Zeitformat
- **WHEN** ein Fenster nicht dem Muster `HH:MM-HH:MM` entspricht oder Beginn und Ende gleich sind
- **THEN** wird die Aktion mit einer Meldung abgelehnt, die das Fenster nennt

#### Scenario: Plan ganz ohne Komfort
- **WHEN** alle sieben Tage leer sind
- **THEN** wird die Aktion abgelehnt, weil die API einen Plan nur aus Absenkung nicht erlaubt

### Requirement: Zielauswahl der Aktionen
Beide Aktionen MUST Thermostate über Gerät, Bereich oder eine Entität der Integration als Ziel annehmen und auf die zugehörigen Heizkörperregler dieser Integration auflösen. Geräte anderer Integrationen im Ziel MUST sie übergehen. Ziele, die keinen solchen Regler ergeben, MUST zu einer Ablehnung führen.

#### Scenario: Ziel über Bereich
- **WHEN** die Aktion den Bereich `wohnung` mit zwei Heizkörperreglern als Ziel hat
- **THEN** wirkt sie auf beide Regler

#### Scenario: Ziel über bestehende Entität
- **WHEN** die Aktion `number.bad_komfort_temperatur` als Ziel hat
- **THEN** wirkt sie auf den Heizkörperregler, zu dem diese Entität gehört

#### Scenario: Kein passendes Ziel
- **WHEN** das Ziel kein Gerät dieser Integration enthält
- **THEN** wird die Aktion mit einer Meldung abgelehnt und nichts gesendet

#### Scenario: Fremdes Gerät mit ungewöhnlicher Kennung
- **WHEN** der Ziel-Bereich neben einem Heizkörperregler ein Gerät einer anderen Integration enthält, dessen Kennung aus drei Teilen besteht
- **THEN** wirkt die Aktion auf den Heizkörperregler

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

### Requirement: Wochenplan ersetzen
Die Aktion `set_schedule` MUST den kompletten Wochenplan jedes Ziel-Thermostats durch den übergebenen Plan ersetzen und den Zeitplan dabei aktivieren (`timerMode` `weekly`). Komfort- und Eco-Temperatur sowie andere Einstellungen des Thermostats MUST unverändert bleiben.

#### Scenario: Plan wird geschrieben
- **WHEN** `set_schedule` mit einem gültigen Plan aufgerufen wird
- **THEN** zeigt die Fritzbox-Oberfläche danach genau diesen Wochenplan als aktiven Zeitplan

#### Scenario: Komfort und Eco bleiben erhalten
- **WHEN** `set_schedule` erfolgreich war
- **THEN** zeigen die Entitäten für Komfort- und Eco-Temperatur dieselben Werte wie vorher

#### Scenario: Zeitplan war deaktiviert
- **WHEN** `set_schedule` für ein Thermostat mit `timerMode` `disabled` aufgerufen wird
- **THEN** ist der Zeitplan danach aktiv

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

### Requirement: Aktualität der Zeitplan-Daten
Die Integration MUST die Zeitplan-Daten aller Heizkörperregler regelmäßig, spätestens alle 10 Minuten, und unmittelbar nach jedem erfolgreichen Schreiben neu von der Box laden. Ist die Box vorübergehend nicht erreichbar, MUST der letzte bekannte Stand bis zu 25 Minuten nach dem letzten erfolgreichen Lesen erhalten bleiben.

#### Scenario: Neuladen nach dem Schreiben
- **WHEN** `set_schedule` erfolgreich war
- **THEN** spiegeln die in Home Assistant gehaltenen Zeitplan-Daten (z. B. in den Diagnosedaten) sofort den neuen Plan wider

#### Scenario: Box kurz nicht erreichbar
- **WHEN** eine regelmäßige Abfrage wegen eines Verbindungsfehlers scheitert
- **THEN** bleiben die zuletzt geladenen Zeitplan-Daten erhalten

#### Scenario: Diagnosedaten enthalten den Timer
- **WHEN** die Diagnosedaten der Integration heruntergeladen werden
- **THEN** enthalten sie je Heizkörperregler das `timer`-Objekt, Zugangsdaten bleiben geschwärzt

### Requirement: Kein verschränktes Schreiben des Timers
`set_schedule` und der Schalter *Zeitplan aktiv* MUST je Config-Entry das Lesen und das folgende Schreiben eines Timers abschließen, bevor ein anderer Aufruf den Timer liest, sodass keiner einen Stand zurückschreibt, den der andere gerade ersetzt.

#### Scenario: Plan speichern während des Einschaltens
- **WHEN** der Schalter eingeschaltet wird und, während er den Timer liest, `set_schedule` einen neuen Plan schreibt
- **THEN** ist danach der neue Plan auf der Box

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
