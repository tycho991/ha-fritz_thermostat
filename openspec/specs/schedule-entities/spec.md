# schedule-entities Specification

## Purpose

Macht den auf der Fritzbox gespeicherten Wochenplan eines FRITZ!DECT-Heizkörperreglers in Home Assistant als Entitäten sichtbar und schaltbar: ein Sensor zeigt die aktuelle Phase und den Plan, ein Schalter aktiviert oder deaktiviert den Plan, ohne dass er verloren geht.

## Requirements

### Requirement: Sensor Zeitplan je Thermostat
Die Integration MUST für jeden Heizkörperregler einen Sensor *Zeitplan* anlegen, der zum selben Gerät gehört wie die Komfort- und Eco-Entitäten. Sein Zustand MUST einer der Werte `comfort`, `eco` oder `off` sein, übersetzt als Komfort, Absenkung und Aus. Liegen für das Thermostat keine Timer-Daten vor, MUST der Sensor nicht verfügbar sein.

#### Scenario: Sensor gehört zum Thermostat
- **WHEN** die Integration mit einem Thermostat „Living room“ eingerichtet wird
- **THEN** gibt es am Gerät „Living room“ einen Sensor *Zeitplan* neben den Entitäten für Komfort- und Eco-Temperatur

#### Scenario: Plan deaktiviert
- **WHEN** die Box für das Thermostat `timerMode: disabled` meldet
- **THEN** ist der Zustand `off`

#### Scenario: Keine Timer-Daten
- **WHEN** die Unit-Konfiguration des Thermostats noch nie geladen werden konnte
- **THEN** ist der Sensor nicht verfügbar

### Requirement: Aktuelle Phase laut Plan
Ist der Plan aktiv, MUST der Zustand die Phase sein, die der Plan zum aktuellen Zeitpunkt in der Zeitzone von Home Assistant vorsieht: `comfort` innerhalb eines Komfort-Fensters, sonst `eco`. Die Woche MUST dabei als Kreis gelten, ein Fenster von Sonntag in den Montag also durchgehend zählen.

#### Scenario: Innerhalb eines Komfort-Fensters
- **WHEN** der Plan `monday: ["06:00-08:00"]` enthält, alle übrigen Tage leer sind und es Montag 07:00 ist
- **THEN** ist der Zustand `comfort`

#### Scenario: Außerhalb der Fenster
- **WHEN** derselbe Plan aktiv ist und es Montag 08:00 ist
- **THEN** ist der Zustand `eco`

#### Scenario: Fenster über den Wochenwechsel
- **WHEN** der Plan `sunday: ["22:00-24:00"]` und `monday: ["00:00-06:00"]` enthält und es Montag 03:00 ist
- **THEN** ist der Zustand `comfort`

### Requirement: Attribute des Sensors
Der Sensor MUST den Plan im Tagesformat der Aktion `get_schedule` als Attribut `schedule` bereitstellen, auch wenn der Plan deaktiviert ist, solange die Box eine Liste liefert. Die Attribute `next_change` (Zeitpunkt mit Zeitzone) und `next_phase` MUST den nächsten Wechsel nennen und leer sein, wenn keiner ansteht: bei deaktiviertem Plan und bei dauerhaftem Komfort.

#### Scenario: Nächster Wechsel am selben Tag
- **WHEN** der Plan `monday: ["06:00-08:00"]` enthält, alle übrigen Tage leer sind und es Montag 07:00 ist
- **THEN** ist `next_change` Montag 08:00 und `next_phase` `eco`

#### Scenario: Nächster Wechsel in der folgenden Woche
- **WHEN** derselbe Plan aktiv ist und es Montag 09:00 ist
- **THEN** ist `next_change` der Montag der folgenden Woche um 06:00 und `next_phase` `comfort`

#### Scenario: Dauerhafter Komfort
- **WHEN** die Box genau den Eintrag comfort@0 liefert
- **THEN** ist der Zustand `comfort`, `schedule` enthält an jedem Tag `["00:00-24:00"]`, `next_change` und `next_phase` sind leer

#### Scenario: Deaktivierter Plan mit Liste
- **WHEN** die Box `timerMode: disabled` und eine gültige `weekly`-Liste liefert
- **THEN** ist der Zustand `off`, `schedule` zeigt den Plan aus der Liste, `next_change` und `next_phase` sind leer

### Requirement: Phasenwechsel ohne Abfrage der Box
Der Sensor MUST zum Zeitpunkt `next_change` seinen Zustand und seine Attribute selbstständig aktualisieren, ohne dafür die Box abzufragen. Neue Daten von der Box MUST er sofort übernehmen.

#### Scenario: Wechsel zur Schaltzeit
- **WHEN** der Zustand um Montag 07:59 `comfort` ist und `next_change` Montag 08:00 lautet
- **THEN** ist der Zustand um Montag 08:00 `eco`, und bis dahin wurde die Box nicht zusätzlich abgefragt

#### Scenario: Plan wurde geändert
- **WHEN** `set_schedule` einen neuen Plan schreibt
- **THEN** zeigt der Sensor nach dem Neuladen den neuen Plan und die daraus folgende Phase

### Requirement: Schalter Zeitplan aktiv je Thermostat
Die Integration MUST für jeden Heizkörperregler einen Schalter *Zeitplan aktiv* am Thermostat-Gerät anlegen. Er MUST eingeschaltet sein, wenn die Box `timerMode: weekly` meldet, sonst ausgeschaltet. Liegen keine Timer-Daten vor, MUST er nicht verfügbar sein.

#### Scenario: Plan aktiv
- **WHEN** die Box `timerMode: weekly` meldet
- **THEN** ist der Schalter eingeschaltet

#### Scenario: Plan deaktiviert
- **WHEN** die Box `timerMode: disabled` meldet
- **THEN** ist der Schalter ausgeschaltet

### Requirement: Plan ausschalten
Beim Ausschalten MUST die Integration den Timer des Thermostats auf `disabled` setzen. Komfort- und Eco-Temperatur sowie Urlaubs- und Sommerzeitraum MUST unverändert bleiben.

#### Scenario: Ausschalten
- **WHEN** der Schalter eines Thermostats mit aktivem Plan ausgeschaltet wird
- **THEN** meldet die Box danach `timerMode: disabled`, der Schalter ist aus, der Sensor zeigt `off`, Komfort- und Eco-Temperatur sind unverändert

### Requirement: Plan einschalten
Beim Einschalten MUST die Integration den Timer auf `weekly` setzen und dabei eine vollständige Liste senden: die aktuelle Liste der Box, wenn sie gültig und nicht leer ist, sonst den gemerkten Plan des Thermostats. Die Liste MUST vor dem Senden nach den Regeln der API geprüft werden.

#### Scenario: Box hat die Liste behalten
- **WHEN** die Box `timerMode: disabled` mit einer gültigen Liste meldet und der Schalter eingeschaltet wird
- **THEN** sendet die Integration `timerMode: weekly` mit genau dieser Liste

#### Scenario: Box hat die Liste verworfen
- **WHEN** die Box `timerMode: disabled` ohne Liste meldet, für das Thermostat ein Plan gemerkt ist und der Schalter eingeschaltet wird
- **THEN** sendet die Integration `timerMode: weekly` mit dem gemerkten Plan, und der Sensor zeigt danach diesen Plan

### Requirement: Letzter Plan wird gemerkt
Die Integration MUST sich je Thermostat den zuletzt von der Box gelesenen gültigen, nicht leeren Wochenplan dauerhaft merken. Der gemerkte Plan MUST einen Neustart von Home Assistant überstehen und MUST gelöscht werden, wenn die Integration entfernt wird.

#### Scenario: Plan übersteht einen Neustart
- **WHEN** die Box einen gültigen Plan liefert, Home Assistant neu startet und die Box danach nur noch `disabled` ohne Liste meldet
- **THEN** stellt das Einschalten den Plan von vor dem Neustart wieder her

#### Scenario: Neuer Plan ersetzt den gemerkten
- **WHEN** `set_schedule` einen neuen Plan schreibt und die Daten neu geladen werden
- **THEN** ist der neue Plan der gemerkte

#### Scenario: Integration entfernt
- **WHEN** der Config-Entry der Integration entfernt wird
- **THEN** sind die gemerkten Pläne dieses Eintrags gelöscht

### Requirement: Einschalten ohne bekannten Plan
Hat die Box keine gültige Liste und ist für das Thermostat kein Plan gemerkt, MUST das Einschalten mit einer übersetzten Fehlermeldung abbrechen, die auf `set_schedule` verweist. Es MUST dann nichts an die Box gesendet werden.

#### Scenario: Kein Plan bekannt
- **WHEN** die Box `disabled` ohne Liste meldet, kein Plan gemerkt ist und der Schalter eingeschaltet wird
- **THEN** erscheint eine Meldung, dass kein Plan bekannt ist und er mit `set_schedule` gesetzt werden kann, die Box erhält keine Anfrage, der Schalter bleibt aus

### Requirement: Fehler beim Schalten
Fehlt dem Fritzbox-Benutzer das Recht zum Schreiben, MUST beim Schalten eine übersetzte Meldung erscheinen, die das Recht *FRITZ!Box Einstellungen* nennt. Andere Fehler der Box MUST als übersetzte Meldung mit dem Fehlertext der Box erscheinen. In beiden Fällen MUST der Schalter seinen bisherigen Zustand behalten.

#### Scenario: Fehlende Rechte
- **WHEN** die Box das Schreiben wegen fehlender Rechte ablehnt
- **THEN** nennt die Meldung das Recht *FRITZ!Box Einstellungen*, und der Schalter behält seinen Zustand

#### Scenario: Box lehnt ab
- **WHEN** die Box das Schalten mit HTTP 400 und einer Fehlermeldung ablehnt
- **THEN** enthält die Meldung den Fehlertext der Box, und der Schalter behält seinen Zustand

### Requirement: Aktualität nach dem Schalten
Nach erfolgreichem Schalten MUST die Integration die Unit-Konfiguration des Thermostats sofort neu laden, sodass Schalter und Sensor den Stand der Box zeigen und nicht bis zur nächsten regulären Abfrage warten.

#### Scenario: Neuladen nach dem Schalten
- **WHEN** der Schalter erfolgreich ausgeschaltet wurde
- **THEN** werden die Timer-Daten unmittelbar danach neu geladen, und der Sensor zeigt `off`

### Requirement: Gemerkte Pläne in den Diagnostics
Die Diagnostics der Integration MUST die gemerkten Pläne je Thermostat enthalten.

#### Scenario: Diagnostics herunterladen
- **WHEN** für ein Thermostat ein Plan gemerkt ist und die Diagnostics heruntergeladen werden
- **THEN** enthalten sie den gemerkten Plan dieses Thermostats

### Requirement: Unerwartete Einträge im Timer
Liefert die Box im Wochenplan Einträge, die kein Objekt sind oder keine ganzzahlige `time` haben, MUST die Integration sie beim Lesen ignorieren und Sensor sowie `get_schedule` aus den übrigen Einträgen bilden.

#### Scenario: Eintrag ohne Zeit
- **WHEN** die Liste comfort@360, reduced@480 und einen Eintrag ohne `time` enthält
- **THEN** zeigt der Sensor den Plan `monday: ["06:00-08:00"]` und bleibt verfügbar
