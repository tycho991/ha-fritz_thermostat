# thermostat-card Specification

## Purpose

Eine mit der Integration ausgelieferte Lovelace-Karte zeigt je Thermostat Wochenplan, Temperaturen und Urlaub und macht sie direkt bearbeitbar. Sie schreibt ausschließlich über die Aktionen und Entitäten der Integration.

## Requirements

### Requirement: Auslieferung mit der Integration
Ist die Integration eingerichtet, MUST die Karte unter dem Typ `custom:fritz-thermostat-card` in jedem Dashboard verfügbar sein, ohne Ressourcen-Eintrag und ohne weiteres HACS-Paket. Sie MUST in der Kartenauswahl des Dashboard-Editors erscheinen. Nach einem Update der Integration MUST der Browser die neue Version der Karte laden statt einer zwischengespeicherten alten.

#### Scenario: Karte nach der Installation
- **WHEN** die Integration per HACS installiert und eingerichtet ist und Home Assistant neu gestartet wurde
- **THEN** lässt sich eine Karte `type: custom:fritz-thermostat-card` in ein Dashboard einfügen und wird angezeigt, ohne dass unter Dashboards → Ressourcen etwas eingetragen wurde

#### Scenario: Kartenauswahl
- **WHEN** im Dashboard-Editor „Karte hinzufügen“ geöffnet wird
- **THEN** erscheint die Karte unter den eigenen Karten mit Namen und Beschreibung

#### Scenario: Update der Integration
- **WHEN** die Integration auf eine neue Version aktualisiert und Home Assistant neu gestartet wurde
- **THEN** lädt das Dashboard die Karte dieser Version

### Requirement: Konfiguration der Karte
Die Karte MUST eine Liste `entities` mit Sensoren *Zeitplan* der Integration annehmen, je einer pro Thermostat. Ohne `entities` MUST sie alle Thermostate der Integration zeigen, sortiert nach Name. Einträge, die kein Sensor *Zeitplan* dieser Integration sind, MUST sie mit einem Hinweis überspringen, der den Eintrag nennt.

#### Scenario: Zwei Räume
- **WHEN** die Karte mit `entities: [sensor.bad_zeitplan, sensor.wohnzimmer_zeitplan]` konfiguriert ist
- **THEN** bietet sie genau die Räume Bad und Wohnzimmer in dieser Reihenfolge an

#### Scenario: Ohne Angabe
- **WHEN** die Karte nur mit `type: custom:fritz-thermostat-card` konfiguriert ist und die Integration drei Thermostate hat
- **THEN** bietet sie alle drei an

#### Scenario: Falscher Eintrag
- **WHEN** `entities` zusätzlich `light.kueche` enthält
- **THEN** zeigt die Karte einen Hinweis, dass `light.kueche` kein Zeitplan-Sensor dieser Integration ist, und die übrigen Räume normal

#### Scenario: Kein Thermostat
- **WHEN** die Karte keinen gültigen Raum findet
- **THEN** zeigt sie einen Hinweis statt Raster und Bedienelementen

### Requirement: Visueller Editor
Die Karte MUST einen visuellen Editor haben, in dem sich die Thermostate auswählen lassen. Zur Auswahl MUST er nur Sensoren *Zeitplan* dieser Integration anbieten. Seine Änderungen MUST er als `entities` in die Konfiguration schreiben.

#### Scenario: Thermostate auswählen
- **WHEN** im Editor der Karte die Räume Bad und Küche ausgewählt werden
- **THEN** enthält die Konfiguration `entities` mit den beiden Zeitplan-Sensoren, und die Vorschau zeigt diese Räume

### Requirement: Raumauswahl
Bei mehr als einem Raum MUST die Karte oben eine Auswahl der Räume zeigen, beschriftet mit dem Namen des Thermostats. Alle übrigen Bereiche der Karte MUST sich auf den gewählten Raum beziehen. Bei genau einem Raum MUST statt der Auswahl sein Name stehen.

#### Scenario: Raum wechseln
- **WHEN** in der Auswahl von Bad auf Wohnzimmer gewechselt wird
- **THEN** zeigen Status, Raster, Temperaturen und Urlaub die Daten des Wohnzimmers

#### Scenario: Wechsel mit ungespeicherten Änderungen
- **WHEN** der Plan des Bads geändert, aber nicht gespeichert ist und auf Wohnzimmer gewechselt wird
- **THEN** fragt die Karte in der Karte selbst, ob die Änderungen verworfen werden sollen, und wechselt erst nach Bestätigung

### Requirement: Status des Raums
Die Karte MUST für den gewählten Raum die aktuelle Phase des Sensors *Zeitplan* (Komfort, Absenkung oder Aus) und, falls vorhanden, den nächsten Wechsel mit Uhrzeit und Phase zeigen. Dazu MUST sie einen Chip *Zeitplan aktiv* mit dem Zustand des Schalters und einen Chip *Urlaub* zeigen. Der Urlaub-Chip MUST den laufenden Zeitraum mit Ende nennen, sonst den nächsten mit Beginn, sonst „kein Urlaub“.

#### Scenario: Plan aktiv, Urlaub geplant
- **WHEN** der Sensor `comfort` mit `next_change` heute 22:00 und `next_phase` `eco` meldet, der Schalter an ist und ein Urlaub ab 20. Dezember 08:00 geplant ist
- **THEN** zeigt die Karte „Komfort, ab 22:00 Absenkung“, den Chip *Zeitplan aktiv* eingeschaltet und den Chip *Urlaub* mit „ab 20.12. 08:00“

#### Scenario: Urlaub läuft
- **WHEN** *Urlaub aktiv* an ist und der laufende Zeitraum am 3. Januar 00:00 endet
- **THEN** ist der Chip *Urlaub* hervorgehoben und nennt „bis 03.01. 00:00“

### Requirement: Zeitplan per Chip schalten
Ein Antippen des Chips *Zeitplan aktiv* MUST den Schalter *Zeitplan aktiv* des Raums umschalten. Lehnt die Integration ab, MUST die Karte die Meldung anzeigen, und der Chip MUST den Zustand des Schalters zeigen.

#### Scenario: Plan ausschalten
- **WHEN** der Chip bei eingeschaltetem Plan angetippt wird
- **THEN** wird der Schalter ausgeschaltet, und Chip und Phase zeigen danach „Aus“

#### Scenario: Kein Plan bekannt
- **WHEN** der Chip angetippt wird und die Integration das Einschalten ablehnt, weil kein Plan bekannt ist
- **THEN** zeigt die Karte diese Meldung, und der Chip bleibt aus

### Requirement: Wochenraster
Die Karte MUST den Plan aus dem Attribut `schedule` des Sensors als Raster zeigen: eine Zeile oder Spalte je Wochentag von Montag bis Sonntag, eine Zeitachse von 00:00 bis 24:00, die Komfort-Fenster als Blöcke mit Beginn und Ende. Ist `schedule` leer, MUST das Raster leer erscheinen und darauf hinweisen, dass noch kein Plan bekannt ist. Ist der Plan deaktiviert, MUST das Raster ihn trotzdem zeigen.

#### Scenario: Plan anzeigen
- **WHEN** `schedule` an Montag `["06:00-08:00", "17:00-22:00"]` enthält
- **THEN** zeigt das Raster am Montag zwei Blöcke, 06:00–08:00 und 17:00–22:00

#### Scenario: Fenster über Mitternacht
- **WHEN** `schedule` an Freitag `["22:00-24:00"]` und an Samstag `["00:00-01:00"]` enthält
- **THEN** zeigt das Raster einen Block am Ende des Freitags und einen am Anfang des Samstags

#### Scenario: Plan deaktiviert
- **WHEN** der Sensor `off` meldet und `schedule` einen Plan enthält
- **THEN** zeigt das Raster diesen Plan

### Requirement: Blöcke bearbeiten
Im Raster MUST sich ein Block verschieben und an Beginn oder Ende in der Länge ändern lassen, mit Maus, Touch und Tastatur. Alle Zeiten MUST dabei auf 15 Minuten einrasten und innerhalb des Tages bleiben. Ein Doppelklick auf eine freie Stelle oder die Schaltfläche „+“ des Tages MUST einen Block von einer Stunde anlegen. Ein ausgewählter Block MUST sich löschen lassen.

#### Scenario: Verschieben
- **WHEN** der Block Montag 06:00–08:00 um 37 Minuten nach rechts gezogen wird
- **THEN** liegt er bei 06:30–08:30

#### Scenario: Länge ändern
- **WHEN** das Ende des Blocks Montag 06:00–08:00 bis kurz vor 09:10 gezogen wird
- **THEN** reicht er von 06:00 bis 09:15

#### Scenario: Grenze des Tages
- **WHEN** der Block Montag 22:00–23:30 über das Tagesende hinaus verschoben wird
- **THEN** liegt er bei 22:30–24:00 und behält seine Länge

#### Scenario: Neuer Block per Doppelklick
- **WHEN** am Dienstag auf eine freie Stelle bei 13:20 doppelt geklickt wird
- **THEN** entsteht ein Block 13:15–14:15

#### Scenario: Neuer Block per Taste
- **WHEN** am Mittwoch ohne Blöcke „+“ gewählt wird
- **THEN** entsteht ein Block von einer Stunde, und er ist ausgewählt

#### Scenario: Block löschen
- **WHEN** ein Block ausgewählt und „Löschen“ gewählt oder die Entf-Taste gedrückt wird
- **THEN** ist der Block entfernt

#### Scenario: Bedienung per Tastatur
- **WHEN** ein Block den Fokus hat und die Pfeiltasten gedrückt werden
- **THEN** verschiebt er sich je Tastendruck um 15 Minuten, mit Umschalt-Taste ändert sich stattdessen sein Ende

### Requirement: Tag kopieren
Die Karte MUST die Blöcke eines Tages auf ausgewählte andere Tage übertragen können. Die Blöcke der Zieltage MUST dabei ersetzt werden.

#### Scenario: Montag auf Werktage
- **WHEN** Montag `["06:00-08:00", "17:00-22:00"]` auf Dienstag bis Freitag kopiert wird
- **THEN** haben Dienstag bis Freitag genau diese beiden Blöcke, ihre bisherigen Blöcke sind ersetzt

### Requirement: Regelprüfung beim Bearbeiten
Die Karte MUST den bearbeiteten Plan nach jeder Änderung nach denselben Regeln prüfen wie `set_schedule`. Bei einem Verstoß MUST sie den Tag und die Regel nennen, den betroffenen Tag markieren und *Speichern* sperren, bis der Verstoß behoben ist. Sich berührende Blöcke, auch über Mitternacht, MUST sie wie die Integration als einen Komfort-Zeitraum zählen.

#### Scenario: Überlappende Blöcke
- **WHEN** am Montag ein Block 07:00–09:00 neben 06:00–08:00 liegt
- **THEN** meldet die Karte überlappende Fenster am Montag und sperrt *Speichern*

#### Scenario: Zu viele Wechsel
- **WHEN** am Dienstag fünf getrennte Blöcke liegen
- **THEN** meldet die Karte zu viele Wechsel am Dienstag und sperrt *Speichern*

#### Scenario: Plan ohne Komfort
- **WHEN** alle Blöcke der Woche gelöscht sind
- **THEN** meldet die Karte, dass ein Plan mindestens einen Komfort-Block braucht, und sperrt *Speichern*

#### Scenario: Berührende Blöcke
- **WHEN** am Sonntag 20:00–24:00 und am Montag 00:00–06:00 liegen
- **THEN** meldet die Karte keinen Verstoß, und beide zählen als ein Komfort-Zeitraum

### Requirement: Plan speichern und verwerfen
Solange der bearbeitete Plan vom Stand des Sensors abweicht, MUST die Karte *Speichern* und *Verwerfen* anbieten. *Speichern* MUST `set_schedule` mit allen sieben Wochentagen für den gewählten Raum aufrufen, auf Wunsch zusätzlich für ausgewählte weitere Räume der Karte. *Verwerfen* MUST den Stand des Sensors wiederherstellen. Nach erfolgreichem Speichern MUST die Karte den neuen Stand des Sensors zeigen.

#### Scenario: Speichern
- **WHEN** im Bad der Montag geändert und *Speichern* gewählt wird
- **THEN** ruft die Karte `set_schedule` mit dem Zeitplan-Sensor des Bads als Ziel und dem vollständigen Plan auf, und nach dem Neuladen zeigt das Raster den gespeicherten Plan ohne ausstehende Änderungen

#### Scenario: Auf weitere Räume anwenden
- **WHEN** beim Speichern zusätzlich Küche und Flur ausgewählt sind
- **THEN** ruft die Karte `set_schedule` einmal mit den drei Zeitplan-Sensoren als Ziel auf

#### Scenario: Verwerfen
- **WHEN** der Plan geändert und *Verwerfen* gewählt wird
- **THEN** zeigt das Raster wieder den Plan aus dem Sensor

### Requirement: Änderungen von außen beim Bearbeiten
Ändert sich der Plan im Sensor, während ungespeicherte Änderungen vorliegen, MUST die Karte die Änderungen behalten und darauf hinweisen, dass der Plan inzwischen auf der Box geändert wurde. Ohne ungespeicherte Änderungen MUST sie den neuen Plan sofort zeigen.

#### Scenario: Plan wird per Automation geändert
- **WHEN** im Bad ungespeicherte Änderungen vorliegen und eine Automation einen neuen Plan schreibt
- **THEN** bleiben die Änderungen im Raster, und ein Hinweis bietet an, sie zu verwerfen und den neuen Plan zu laden

### Requirement: Temperaturen einstellen
Die Karte MUST für den gewählten Raum Felder für Komfort-, Eco- und Urlaubstemperatur zeigen, mit den Grenzen und der Schrittweite der jeweiligen Number. Eine Änderung MUST über `number.set_value` an diese Number gehen. Lehnt die Integration ab, MUST die Karte die Meldung zeigen und das Feld den Wert der Number.

#### Scenario: Komfort ändern
- **WHEN** im Feld Komfort 21,5 eingegeben und bestätigt wird
- **THEN** ruft die Karte `number.set_value` für die Number *Komfort-Temperatur* des Raums mit 21,5 auf

#### Scenario: Urlaubstemperatur unbekannt
- **WHEN** die Number *Urlaubstemperatur* den Zustand `unknown` hat
- **THEN** ist das Feld leer, und ein Platzhalter weist darauf hin, dass noch keine Urlaubstemperatur bekannt ist

### Requirement: Urlaubsliste
Der Reiter Urlaub MUST die Zeiträume aus dem Attribut `periods` von *Urlaub aktiv* zeigen, sortiert nach Beginn, je mit Beginn und Ende als Datum und Uhrzeit. Ein laufender Zeitraum MUST als laufend markiert sein. Ohne Zeiträume MUST ein Hinweis erscheinen.

#### Scenario: Zwei Zeiträume
- **WHEN** `periods` die Zeiträume 20.12. 08:00–04.01. 00:00 und 10.02. 00:00–15.02. 00:00 enthält
- **THEN** zeigt die Liste beide in dieser Reihenfolge

### Requirement: Urlaub hinzufügen
Die Karte MUST einen Urlaub mit Beginn und Ende hinzufügen können, jeweils Datum und volle Stunde, und optional mit Temperatur. Sie MUST dafür `set_holiday` aufrufen, auf Wunsch für alle Räume der Karte. Ohne Temperatur MUST sie keine mitsenden. Die Integration nimmt dann die bekannte. Ist keine bekannt, MUST die Karte das Feld als Pflichtfeld markieren.

#### Scenario: Urlaub planen
- **WHEN** im Bad Beginn 20.12. 08:00, Ende 04.01. 00:00 und keine Temperatur eingegeben werden und die Urlaubstemperatur 16 °C bekannt ist
- **THEN** ruft die Karte `set_holiday` mit diesem Beginn und Ende ohne `temperature` für das Bad auf

#### Scenario: Keine Urlaubstemperatur bekannt
- **WHEN** die Number *Urlaubstemperatur* des Raums `unknown` ist
- **THEN** verlangt das Formular eine Temperatur, bevor es abgeschickt werden kann

#### Scenario: Für alle Räume
- **WHEN** „für alle Räume“ gewählt ist
- **THEN** ruft die Karte `set_holiday` einmal mit allen Zeitplan-Sensoren der Karte als Ziel auf

### Requirement: Urlaub entfernen
Jeder Zeitraum der Liste MUST sich entfernen lassen. Die Karte MUST dafür `clear_holidays` mit Datum und Uhrzeit seines Beginns für den gewählten Raum aufrufen, nach einer Bestätigung in der Karte. Andere Zeiträume MUST erhalten bleiben, auch wenn sie am selben Tag beginnen.

#### Scenario: Zeitraum entfernen
- **WHEN** beim Zeitraum ab 20.12. 08:00 „Entfernen“ gewählt und bestätigt wird
- **THEN** ruft die Karte `clear_holidays` mit `start: 2026-12-20 08:00:00` für den Raum auf

#### Scenario: Zwei Zeiträume am selben Tag
- **WHEN** Zeiträume am 20.12. 08:00–12:00 und vom 20.12. 18:00 bis 03.01. 00:00 bestehen und nur der erste entfernt wird
- **THEN** bleibt der Zeitraum ab 20.12. 18:00 in der Liste

### Requirement: Abwesenheit starten und beenden
Läuft kein Urlaub, MUST die Karte „Jetzt abwesend bis …“ mit Datum und voller Stunde anbieten und dafür `start_absence` aufrufen. Läuft ein Urlaub, MUST sie stattdessen „Abwesenheit beenden“ anbieten und dafür `end_absence` aufrufen. Beides MUST sich auf alle Räume der Karte anwenden lassen.

#### Scenario: Abwesenheit starten
- **WHEN** kein Urlaub läuft und „Jetzt abwesend bis“ 30.11. 18:00 gewählt wird
- **THEN** ruft die Karte `start_absence` mit `until` 30.11. 18:00 für den Raum auf

#### Scenario: Abwesenheit beenden
- **WHEN** *Urlaub aktiv* an ist und „Abwesenheit beenden“ gewählt wird
- **THEN** ruft die Karte `end_absence` für den Raum auf

### Requirement: Fehlermeldungen in der Karte
Lehnt die Integration einen Aufruf ab, MUST die Karte die Meldung in der Sprache des Nutzers in der Karte anzeigen, mit denselben Angaben wie die Meldung der Integration. Eingaben und ungespeicherte Änderungen MUST sie dabei behalten. Während ein Aufruf läuft, MUST die auslösende Schaltfläche gesperrt sein.

#### Scenario: Box lehnt Plan ab
- **WHEN** *Speichern* fehlschlägt, weil dem Fritzbox-Benutzer das Recht *FRITZ!Box Einstellungen* fehlt
- **THEN** zeigt die Karte die übersetzte Meldung mit diesem Recht, und die Änderungen im Raster bleiben erhalten

#### Scenario: Urlaub überschneidet sich
- **WHEN** ein Urlaub hinzugefügt wird, der sich mit einem vorhandenen überschneidet
- **THEN** zeigt die Karte die Meldung der Integration zur Überschneidung, und das Formular behält die Eingaben

### Requirement: Sprache der Karte
Alle Texte der Karte MUST auf Deutsch erscheinen, wenn die Sprache des Nutzers Deutsch ist, sonst auf Englisch. Datum und Uhrzeit MUST sie im Format der Spracheinstellung des Nutzers und in der Zeitzone von Home Assistant zeigen.

#### Scenario: Englische Oberfläche
- **WHEN** der Nutzer Englisch eingestellt hat
- **THEN** heißen die Reiter „Schedule“ und „Holiday“, und Fehlermeldungen erscheinen auf Englisch

### Requirement: Darstellung
Die Karte MUST die Farben des aktiven Themes nutzen und im hellen wie im dunklen Theme lesbar sein. Auf Handy-Breite (ab 360 Pixel) MUST sie ohne waagrechtes Scrollen der Seite bedienbar sein. Bedienelemente MUST eine zugängliche Beschriftung haben.

#### Scenario: Dunkles Theme
- **WHEN** das dunkle Theme aktiv ist
- **THEN** heben sich Komfort-Blöcke, Texte und Chips deutlich vom Hintergrund ab

#### Scenario: Handy
- **WHEN** die Karte in der HA-App auf einem Handy mit 360 Pixel Breite geöffnet wird
- **THEN** sind Raster, Temperaturen und Urlaub ohne waagrechtes Scrollen der Seite bedienbar

### Requirement: Nicht verfügbare Daten
Ist der Sensor *Zeitplan* eines Raums nicht verfügbar, MUST die Karte das Raster als nicht verfügbar kennzeichnen und seine Bearbeitung sperren. Fehlt eine andere Entität des Raums oder ist sie nicht verfügbar, MUST nur das zugehörige Bedienelement gesperrt sein.

#### Scenario: Timer-Daten fehlen
- **WHEN** der Sensor *Zeitplan* des Raums `unavailable` ist
- **THEN** zeigt die Karte das Raster als nicht verfügbar und bietet weder Bearbeiten noch *Speichern* an, Temperaturen bleiben bedienbar

### Requirement: Konfiguration verknüpfter Räume
Die Karte MUST die optionalen Schlüssel `linked` (Wahrheitswert) und `title` (Text) annehmen und bei einem anderen Typ einen Konfigurationsfehler zeigen. Verknüpft MUST die Karte nur sein, wenn `linked: true` gesetzt ist und sie mehr als einen Raum hat. Sonst MUST sie sich wie bisher verhalten.

#### Scenario: Ohne linked
- **WHEN** die Karte zwei Sensoren *Zeitplan* ohne `linked` zeigt
- **THEN** bietet sie die Raumauswahl und beim Speichern „Auch speichern für“ wie bisher

#### Scenario: linked mit einem Raum
- **WHEN** die Karte mit `linked: true` und nur einem Sensor *Zeitplan* konfiguriert ist
- **THEN** verhält sie sich wie eine Karte mit diesem einen Raum

### Requirement: Anzeige verknüpfter Räume
Verknüpft MUST die Karte Plan, Status und Temperaturen des ersten Raums zeigen, ohne Raumauswahl. Als Überschrift MUST sie `title` zeigen, sonst die Raumnamen, und darunter die Räume nennen, für die Änderungen gelten. Unterscheiden sich die Räume in Plan, Zeitplan-Schalter, Komfort-, Eco- oder Urlaubstemperatur, MUST ein Hinweis nennen, worin, und dass die Werte des ersten Raums angezeigt sind. Nicht verfügbare Werte zählen nicht als Unterschied.

#### Scenario: Zwei Regler eines Zimmers
- **WHEN** die Karte mit `linked: true`, `title: Bad` und den Sensoren *Zeitplan* der Regler „Bad links“ und „Bad rechts“ konfiguriert ist
- **THEN** zeigt sie die Überschrift „Bad“, nennt beide Regler und hat keine Raumauswahl

#### Scenario: Unterschiedliche Komfort-Temperatur
- **WHEN** der linke Regler 21 °C und der rechte 22 °C als Komfort-Temperatur hat
- **THEN** nennt der Hinweis „Komfort“, und das Feld zeigt 21 °C

#### Scenario: Ein Regler nicht lesbar
- **WHEN** einer von zwei Reglern nicht verfügbar ist und die lesbaren Werte gleich sind
- **THEN** zeigt die Karte keinen Hinweis auf Unterschiede

### Requirement: Schreiben für verknüpfte Räume
Verknüpft MUST jede Änderung für alle Räume gelten:
- *Speichern* schreibt den Plan mit einem `set_schedule` auf alle Räume, ohne Auswahl.
- Komfort- und Eco-Temperatur gehen an alle Räume.
- *Zeitplan aktiv* schaltet alle entgegen dem gezeigten Raum.
- Urlaub und Abwesenheit gelten ohne Häkchen „für alle Räume“ für alle Räume. *Entfernen* trifft Räume mit genau diesem Beginn und Ende.
- Läuft in einem Teil der Räume ein Urlaub, gilt eine neue Abwesenheit nur für die übrigen.

#### Scenario: Speichern für beide
- **WHEN** in einer verknüpften Karte mit zwei Räumen ein Block verschoben und *Speichern* gewählt wird
- **THEN** geht ein Aufruf von `set_schedule` an beide Sensoren *Zeitplan*, und die Leiste zeigt keine Auswahl „Auch speichern für“

#### Scenario: Zeitplan ausschalten
- **WHEN** der gezeigte Raum seinen Zeitplan aktiv hat und *Zeitplan aktiv* angetippt wird
- **THEN** werden die Schalter *Zeitplan aktiv* beider Räume ausgeschaltet

### Requirement: Gespeicherter Plan trifft ein
Nach erfolgreichem Speichern MUST die Karte die Leiste *Speichern*/*Verwerfen* entfernen, sobald der Sensor den gespeicherten Plan zeigt. Pläne MUST dabei als gleich gelten, wenn sie dieselben Komfort-Zeiträume ergeben. Andere Änderungen am Sensor, etwa ein Phasenwechsel oder ein nicht verfügbarer Zustand, MUST nicht als eingetroffener Plan gelten.

#### Scenario: Berührende Blöcke
- **WHEN** der gespeicherte Plan 08:00–18:00 enthält, der Nutzer daraus 08:00–12:00 und 12:00–18:00 macht und speichert
- **THEN** zeigt die Karte nach dem Speichern 08:00–18:00 ohne ausstehende Änderungen

#### Scenario: Phasenwechsel nach dem Speichern
- **WHEN** der Plan gespeichert ist, der neue Plan noch nicht eingetroffen ist und der Sensor nur die Phase wechselt
- **THEN** behält die Karte den bearbeiteten Plan

### Requirement: Änderungen nach dem Speichern
Ändert der Nutzer den Plan nach dem Speichern, bevor der gespeicherte Plan eintrifft, MUST die Karte diese Änderungen behalten. Der eingetroffene Plan MUST dabei als neuer Ausgangsstand gelten, ohne Hinweis auf eine Änderung von außen.

#### Scenario: Weiter bearbeiten
- **WHEN** der Montag gespeichert wurde, der Nutzer gleich danach den Dienstag ändert und dann der gespeicherte Plan eintrifft
- **THEN** zeigt das Raster weiter den geänderten Dienstag, *Speichern* und *Verwerfen* sind verfügbar, und kein Hinweis auf eine Änderung von außen erscheint

### Requirement: Heutiger Tag im Wochenraster
Das Wochenraster MUST die Zeile des heutigen Wochentags hervorheben, in der Zeitzone von Home Assistant. Die Hervorhebung MUST sich vom übrigen Raster im hellen wie im dunklen Theme deutlich abheben und für Screenreader als heutiges Datum erkennbar sein. Um Mitternacht MUST sie ohne Neuladen der Seite auf den nächsten Tag wechseln. Sie MUST auch gelten, wenn der Plan deaktiviert oder leer ist oder ungespeicherte Änderungen hat.

#### Scenario: Montag
- **WHEN** es in der Zeitzone von Home Assistant Montag ist
- **THEN** ist die Zeile *Mo* hervorgehoben und keine andere

#### Scenario: Gerät in anderer Zeitzone
- **WHEN** Home Assistant auf `Europe/Berlin` steht, das Gerät auf `America/New_York`, und es in Berlin Dienstag 01:00 ist
- **THEN** ist die Zeile *Di* hervorgehoben

#### Scenario: Mitternacht
- **WHEN** die Karte über Mitternacht von Sonntag auf Montag offen ist
- **THEN** wechselt die Hervorhebung spätestens eine Minute nach Mitternacht von *So* auf *Mo*

#### Scenario: Ziehen über Mitternacht
- **WHEN** ein Block gezogen wird, während der Tag wechselt
- **THEN** bricht das Ziehen nicht ab, und die Hervorhebung wechselt nach dem Loslassen

### Requirement: Marker der aktuellen Uhrzeit
Das Wochenraster MUST die aktuelle Uhrzeit in der Zeitzone von Home Assistant als senkrechte Linie zeigen: kräftig auf der Spur des heutigen Tages, blass auf den übrigen, über den Blöcken. Über dem Raster MUST die Uhrzeit als Text stehen, ohne von Achsenzahlen überdeckt zu werden. Die Linie MUST spätestens eine Minute nach jeder vollen Minute an der neuen Stelle stehen.

#### Scenario: Uhrzeit anzeigen
- **WHEN** es Montag 17:34 ist
- **THEN** steht die Linie bei 17:34 auf der Achse, kräftig in der Zeile *Mo*, und über dem Raster steht „17:34“

#### Scenario: Linie rückt weiter
- **WHEN** die Karte von 17:34 bis 17:36 offen ist
- **THEN** steht die Linie danach bei 17:36, ohne dass die Seite neu geladen wurde

#### Scenario: Achsenzahl unter der Uhrzeit
- **WHEN** die Karte schmal ist und es 17:50 ist
- **THEN** ist die Achsenzahl 18 ausgeblendet, die übrigen sind sichtbar

#### Scenario: Seite war im Hintergrund
- **WHEN** die App eine Stunde im Hintergrund war und wieder geöffnet wird
- **THEN** zeigt die Linie sofort die aktuelle Uhrzeit

#### Scenario: Dialog der Karte mit Regler
- **WHEN** der Wochenplan-Dialog der Karte mit Regler geöffnet wird
- **THEN** zeigt sein Raster den heutigen Tag und die Linie der aktuellen Uhrzeit wie die Thermostat-Karte

### Requirement: Marker stört die Bedienung nicht
Linie, Uhrzeit und Hervorhebung des Tages MUST keine Eingaben annehmen. Das Weiterrücken der Linie MUST weder Fokus noch Auswahl noch ein laufendes Ziehen beenden.

#### Scenario: Block unter der Linie
- **WHEN** die Linie über einem Komfort-Block steht und dieser Block angetippt oder gezogen wird
- **THEN** wird der Block ausgewählt oder verschoben wie ohne Linie

#### Scenario: Ziehen über einen Minutenwechsel
- **WHEN** ein Block gezogen wird und dabei eine volle Minute vergeht
- **THEN** bricht das Ziehen nicht ab, und der Block bleibt ausgewählt

#### Scenario: Fokus bleibt
- **WHEN** ein Block den Tastaturfokus hat und eine volle Minute vergeht
- **THEN** hat derselbe Block weiter den Fokus

### Requirement: Unbekannte Urlaubszeiträume
Sind die Zeiträume eines Thermostats unbekannt, MUST die Karte „nicht verfügbar“ anzeigen und nicht, dass kein Urlaub geplant ist. Meldet die Box, dass ein Urlaub läuft, MUST der Chip das zeigen.

#### Scenario: Zeiträume unbekannt
- **WHEN** das Attribut `periods` des Binary Sensors leer (`null`) ist
- **THEN** zeigt die Urlaubsliste „nicht verfügbar“, ebenso der Urlaubs-Chip, solange kein Urlaub läuft

#### Scenario: Späterer Urlaub in einem anderen Raum
- **WHEN** die Zeiträume eines verknüpften Raums unbekannt sind, ein anderer einen Urlaub im nächsten Jahr hat und keiner läuft
- **THEN** zeigt der Urlaubs-Chip „nicht verfügbar“

### Requirement: Block drücken nach einer Eingabe
Drückt der Nutzer direkt nach dem Tippen einer Temperatur auf einen Block, MUST die Karte die Temperatur senden und danach weiter alle Zustandsänderungen zeigen.

#### Scenario: Temperatur getippt, dann Block gedrückt
- **WHEN** im Feld Komfort 21,5 steht, ohne dass das Feld verlassen wurde, und der Nutzer auf einen Block drückt
- **THEN** wird 21,5 gesendet, und ein späterer Phasenwechsel erscheint in der Karte

### Requirement: Urlaubstemperatur bei unbekannten Zeiträumen
Sind die Zeiträume eines Thermostats unbekannt, MUST die Karte die Temperatur für einen neuen Urlaub freiwillig lassen und darauf hinweisen, dass sonst die zuletzt bekannte gilt.

#### Scenario: Thermostat nicht lesbar
- **WHEN** `periods` leer (`null`) und die Number *Urlaubstemperatur* nicht verfügbar ist
- **THEN** ist das Temperaturfeld kein Pflichtfeld

### Requirement: Ziehen bei geändertem Plan
Steht der gezogene Block beim Loslassen nicht mehr unverändert an seiner Stelle im Plan, MUST die Karte das Ziehen verwerfen, ohne einen Block zu ändern. Verschwindet der Block während des Ziehens, MUST die Karte danach weiter alle Zustandsänderungen zeigen.

#### Scenario: Neuer Plan während des Ziehens
- **WHEN** ein Block gezogen wird und inzwischen ein Plan ankommt, der an dieser Stelle keinen oder einen anderen Block hat
- **THEN** zeigt die Karte nach dem Loslassen den neuen Plan ohne ungespeicherte Änderungen

#### Scenario: Löschen während des Ziehens
- **WHEN** der gezogene Block per Taste gelöscht wird
- **THEN** erscheint ein späterer Phasenwechsel in der Karte

### Requirement: Texte nach einem Verbindungsfehler
Lassen sich die übersetzten Fehlertexte nicht laden, MUST die Karte es ohne Neuladen der Seite erneut versuchen.

#### Scenario: Ein Fehler beim Laden
- **WHEN** das erste Laden scheitert und ein späteres gelingt
- **THEN** zeigt die Regelprüfung übersetzte Sätze

### Requirement: Zahlenformat im Urlaubshinweis
Der Hinweis zur Urlaubstemperatur MUST die Temperatur mit dem Dezimalzeichen der Sprache des Nutzers zeigen.

#### Scenario: Deutsche Oberfläche
- **WHEN** 16 °C bekannt sind und die Sprache Deutsch ist
- **THEN** nennt der Hinweis „16,0 °C“

### Requirement: Urlaub verknüpfter Räume
Verknüpft MUST Urlaubs-Chip und Urlaubsliste die Zeiträume aller Räume zeigen; ein Zeitraum, den nicht alle haben, MUST seine Räume nennen. Läuft in einem Raum ein Urlaub, MUST er sich beenden lassen, und für verfügbare Räume ohne Urlaub MUST sich eine Abwesenheit starten lassen, ohne laufende Urlaube zu ändern. Ist für einen der Räume keine Urlaubstemperatur bekannt, MUST das Feld ein Pflichtfeld sein.

#### Scenario: Urlaub nur am zweiten Thermostat
- **WHEN** nur der zweite Raum einen Zeitraum hat
- **THEN** zeigt die Karte ihn mit dessen Namen, und *Entfernen* ruft `clear_holidays` nur für diesen Raum auf

#### Scenario: Abwesenheit neben laufendem Urlaub
- **WHEN** ein Raum bis zum 9. Januar im Urlaub ist und für die Karte eine Abwesenheit gestartet wird
- **THEN** geht `start_absence` nur an den anderen Raum, und der laufende Urlaub bleibt

#### Scenario: Gleicher Beginn, anderes Ende
- **WHEN** ein Raum vom 20.12. bis 02.01. und der andere vom 20.12. bis 09.01. im Urlaub ist
- **THEN** nennt der Chip den 09.01., und *Entfernen* beim ersten Zeitraum trifft nur dessen Raum
