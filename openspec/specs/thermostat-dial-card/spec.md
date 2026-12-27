# thermostat-dial-card Specification

## Purpose

Eine mit der Integration ausgelieferte Karte zeigt die eingebaute Thermostat-Karte von Home Assistant für ein FRITZ!DECT-Thermostat und öffnet über ein kleines Symbol den Wochenplan-Editor dieses Thermostats in einem Dialog.

## Requirements

### Requirement: Auslieferung mit der Integration
Ist die Integration eingerichtet, MUST die Karte unter dem Typ `custom:fritz-thermostat-dial` in jedem Dashboard verfügbar sein, ohne Ressourcen-Eintrag und ohne weiteres Paket. Sie MUST in der Kartenauswahl des Dashboard-Editors mit Namen und Beschreibung erscheinen. Nach einem Update der Integration MUST der Browser die neue Version der Karte laden.

#### Scenario: Karte nach der Installation
- **WHEN** die Integration installiert und eingerichtet ist und Home Assistant neu gestartet wurde
- **THEN** lässt sich eine Karte `type: custom:fritz-thermostat-dial` in ein Dashboard einfügen, ohne dass unter Dashboards → Ressourcen etwas eingetragen wurde

#### Scenario: Kartenauswahl
- **WHEN** im Dashboard-Editor „Karte hinzufügen“ geöffnet wird
- **THEN** erscheint die Karte unter den eigenen Karten neben der Karte „FRITZ!DECT Thermostat“

### Requirement: Konfiguration der Karte
Die Karte MUST eine Klima-Entität im Schlüssel `entity` verlangen und ohne ihn eine Fehlermeldung der Konfiguration zeigen. Optional MUST sie im Schlüssel `schedule_entity` einen Sensor *Zeitplan* dieser Integration oder eine Liste solcher Sensoren annehmen. Alle übrigen Schlüssel MUST sie unverändert an die eingebaute Thermostat-Karte weitergeben.

#### Scenario: Minimale Konfiguration
- **WHEN** die Karte mit `entity: climate.buero` konfiguriert ist
- **THEN** zeigt sie die Thermostat-Karte dieser Klima-Entität und ordnet den Sensor *Zeitplan* selbst zu

#### Scenario: Optionen der Thermostat-Karte
- **WHEN** die Konfiguration zusätzlich `name: Büro` und `show_current_as_primary: true` enthält
- **THEN** zeigt die eingebettete Thermostat-Karte den Namen „Büro“ und die Ist-Temperatur als Hauptwert, genau wie eine Karte `type: thermostat` mit diesen Schlüsseln

#### Scenario: Ohne Klima-Entität
- **WHEN** die Konfiguration keinen Schlüssel `entity` enthält
- **THEN** zeigt Home Assistant den Konfigurationsfehler der Karte statt der Karte

### Requirement: Darstellung der Thermostat-Karte
Die Karte MUST die eingebaute Thermostat-Karte von Home Assistant für die konfigurierte Klima-Entität in deren eigenem Aussehen und mit deren eigener Bedienung zeigen. Größe und Platz im Raster des Dashboards MUST sie von der Thermostat-Karte übernehmen.

#### Scenario: Solltemperatur ändern
- **WHEN** in der Karte am Regler die Solltemperatur erhöht wird
- **THEN** ändert sich die Solltemperatur der Klima-Entität wie bei einer Karte `type: thermostat`

#### Scenario: Detailansicht
- **WHEN** das Symbol ⋮ oben rechts angetippt wird
- **THEN** öffnet sich wie gewohnt die Detailansicht der Klima-Entität

### Requirement: Zuordnung zum Sensor Zeitplan
Die Karte MUST den Sensor *Zeitplan* in dieser Reihenfolge bestimmen:
1. den Sensor aus `schedule_entity`, wenn gesetzt;
2. sonst den Sensor *Zeitplan* mit derselben AIN wie die Klima-Entität der AVM-Integration, unabhängig von Leerzeichen;
3. sonst den Sensor *Zeitplan*, dessen Gerät denselben Namen trägt wie das Gerät der Klima-Entität (ohne Groß- und Kleinschreibung und Leerzeichen am Rand).

#### Scenario: Zuordnung über die AIN
- **WHEN** die Klima-Entität der AVM-Integration zum Thermostat mit der AIN `12345 0000001` gehört und es dazu einen Sensor *Zeitplan* gibt
- **THEN** öffnet das Symbol den Wochenplan dieses Sensors, auch wenn die Geräte in den beiden Integrationen unterschiedlich heißen

#### Scenario: Zuordnung über den Namen
- **WHEN** keine AIN passt, das Gerät der Klima-Entität „FRITZ!DECT 301 Bad“ heißt und das Gerät eines Sensors *Zeitplan* „ FRITZ!DECT 301 Bad“
- **THEN** ordnet die Karte diesen Sensor zu

#### Scenario: Ausdrückliche Angabe
- **WHEN** `schedule_entity: sensor.bad_zeitplan` gesetzt ist und die AIN auf einen anderen Sensor passen würde
- **THEN** öffnet das Symbol den Wochenplan von `sensor.bad_zeitplan`

### Requirement: Gruppe von Thermostaten
Trägt die Klima-Entität im Attribut `entity_id` oder, wie bei *Climate Group Helper*, `member_entities` eine Liste von Klima-Entitäten, MUST die Karte sie als Gruppe behandeln. Ohne `schedule_entity` MUST sie für jedes Mitglied den Sensor *Zeitplan* wie bei einem einzelnen Regler bestimmen. Nur wenn jedes Mitglied genau einen hat, MUST sie die Sensoren aller Mitglieder zuordnen. Sonst MUST das Symbol gesperrt sein und nennen, dass nicht für jeden Regler der Gruppe ein Wochenplan gefunden wurde.

#### Scenario: Gruppe aus zwei Reglern
- **WHEN** `entity: climate.bad` eine Gruppe mit den Klima-Entitäten der AVM-Integration für „Bad links“ und „Bad rechts“ ist
- **THEN** ordnet die Karte die Sensoren *Zeitplan* beider Regler zu, und das Symbol öffnet den Dialog

#### Scenario: Mitglied ohne Wochenplan
- **WHEN** eines der Mitglieder keinen passenden Sensor *Zeitplan* hat
- **THEN** ordnet die Karte keinen Sensor zu, und das Symbol ist gesperrt

### Requirement: Mehrere Sensoren in schedule_entity
Ist `schedule_entity` eine Liste, MUST die Karte genau diese Sensoren *Zeitplan* zuordnen, für eine Gruppe wie für einen einzelnen Regler. Ist ein Eintrag kein Sensor *Zeitplan* dieser Integration, MUST sie keinen Sensor zuordnen und den ersten falschen Eintrag im Hinweis nennen.

#### Scenario: Liste in schedule_entity
- **WHEN** `schedule_entity: [sensor.links_zeitplan, sensor.rechts_zeitplan]` gesetzt ist und einer der Einträge kein Sensor *Zeitplan* dieser Integration ist
- **THEN** zeigt die Karte einen Hinweis mit diesem Eintrag, und das Symbol ist gesperrt

### Requirement: Keine unsichere Zuordnung
Passen beim Gerätenamen mehrere Sensoren *Zeitplan*, MUST die Karte keinen zuordnen. Ist `schedule_entity` gesetzt, aber kein Sensor *Zeitplan* dieser Integration, MUST sie einen Hinweis zeigen, der den Eintrag nennt, und keinen anderen Sensor zuordnen.

#### Scenario: Zwei gleich benannte Geräte
- **WHEN** keine AIN passt und zwei Sensoren *Zeitplan* zu Geräten mit dem Namen „FRITZ!DECT 301 Bad“ gehören
- **THEN** ordnet die Karte keinen Sensor zu, und das Symbol ist gesperrt

#### Scenario: Falscher Eintrag
- **WHEN** `schedule_entity` auf `sensor.temperatur_bad` zeigt, der kein Sensor *Zeitplan* dieser Integration ist
- **THEN** zeigt die Karte einen Hinweis mit `sensor.temperatur_bad`, und das Symbol ist gesperrt

### Requirement: Symbol zum Wochenplan
Die Karte MUST oben links über der Thermostat-Karte ein kleines Kalender-Symbol zeigen. Es MUST eine zugängliche Beschriftung haben und per Tastatur erreichbar sein. Es MUST die Bedienelemente der Thermostat-Karte frei lassen. Ist kein Sensor *Zeitplan* zugeordnet, MUST das Symbol gesperrt sein und als Erklärung nennen, dass `schedule_entity` gesetzt werden muss.

#### Scenario: Symbol antippen
- **WHEN** das Kalender-Symbol angetippt wird und ein Sensor *Zeitplan* zugeordnet ist
- **THEN** öffnet sich der Dialog mit dem Wochenplan dieses Thermostats

#### Scenario: Kein Sensor gefunden
- **WHEN** zur Klima-Entität kein Sensor *Zeitplan* gefunden wird
- **THEN** zeigt die Karte die Thermostat-Karte normal, das Symbol ist gesperrt, und seine Beschriftung nennt `schedule_entity`

### Requirement: Dialog mit dem Wochenplan
Der Dialog MUST die Karte `fritz-thermostat-card` mit genau den zugeordneten Sensoren *Zeitplan* zeigen, mit Wochenraster, Temperaturen und Urlaub und demselben Verhalten wie im Dashboard. Er MUST sich über eine Schaltfläche ✕, die Escape-Taste und einen Tipp neben den Dialog schließen lassen. Solange er offen ist, MUST er über dem Dashboard liegen und den Fokus halten. Beim Schließen MUST der Fokus auf das Symbol zurückkehren.

#### Scenario: Plan im Dialog speichern
- **WHEN** im Dialog ein Block verschoben und *Speichern* gewählt wird
- **THEN** wird der Plan wie in der Karte `fritz-thermostat-card` über `set_schedule` geschrieben, und der Dialog bleibt offen

#### Scenario: Schließen mit Escape
- **WHEN** der Dialog offen ist und Escape gedrückt wird
- **THEN** schließt sich der Dialog, und der Fokus liegt auf dem Kalender-Symbol

### Requirement: Dialog einer Gruppe
Sind mehrere Sensoren *Zeitplan* zugeordnet, MUST der Dialog sie mit `linked: true` zeigen, sodass jede Änderung für alle gilt. Als `title` MUST er den Namen der Karte zeigen, sonst den Namen der Klima-Entität.

#### Scenario: Plan einer Gruppe speichern
- **WHEN** im Dialog einer Gruppe aus zwei Reglern ein Block verschoben und *Speichern* gewählt wird
- **THEN** schreibt ein Aufruf von `set_schedule` den Plan auf die Sensoren *Zeitplan* beider Regler

### Requirement: Ungespeicherte Änderungen im Dialog
Schließt der Nutzer den Dialog mit ungespeicherten Änderungen am Wochenplan, MUST die Karte diese Änderungen behalten, solange die Seite geöffnet bleibt. Beim nächsten Öffnen MUST der Dialog sie mit der Leiste zum Speichern und Verwerfen zeigen. Das Symbol MUST in dieser Zeit erkennbar markieren, dass ungespeicherte Änderungen vorliegen. Sind sie gespeichert, MUST die Markierung verschwinden, auch wenn der Dialog während des Speicherns geschlossen wurde.

#### Scenario: Wieder öffnen
- **WHEN** im Dialog ein Block verschoben, der Dialog ohne Speichern geschlossen und wieder geöffnet wird
- **THEN** zeigt das Raster den verschobenen Block, und *Speichern* und *Verwerfen* sind verfügbar

#### Scenario: Während des Speicherns geschlossen
- **WHEN** der Nutzer speichert und den Dialog schließt, bevor die Box geantwortet hat
- **THEN** verschwindet die Markierung, sobald der neue Plan angekommen ist

### Requirement: Visueller Editor
Die Karte MUST einen visuellen Editor haben mit:
- einer Auswahl der Klima-Entität, die Klima-Entitäten der AVM-Integration und Gruppen mit mindestens einer davon anbietet;
- einer optionalen Auswahl eines oder mehrerer Sensoren *Zeitplan*, die nur Sensoren *Zeitplan* dieser Integration anbietet;
- einem optionalen Namen.

Leere optionale Felder MUST er aus der Konfiguration entfernen.

#### Scenario: Thermostat wählen
- **WHEN** im Editor die Klima-Entität des Büros gewählt wird
- **THEN** enthält die Konfiguration `entity` mit dieser Entität, und die Vorschau zeigt die Thermostat-Karte mit dem Kalender-Symbol

### Requirement: Vorschlag beim Hinzufügen
Beim Hinzufügen aus der Kartenauswahl MUST die Karte eine Klima-Entität der AVM-Integration vorschlagen, wenn es eine gibt. Gibt es keine, MUST sie ohne Klima-Entität starten und den Hinweis auf die fehlende AVM-Integration zeigen.

#### Scenario: Vorschlag mit AVM-Integration
- **WHEN** die Karte auf einer Instanz mit AVM-Integration aus der Kartenauswahl hinzugefügt wird
- **THEN** ist eine Klima-Entität der AVM-Integration vorausgewählt, und die Vorschau zeigt die Thermostat-Karte mit Symbol

### Requirement: Ohne AVM-Integration
Gibt es keine Klima-Entität der AVM-Integration *FRITZ!SmartHome* oder fehlt die konfigurierte Klima-Entität, MUST die Karte statt der Thermostat-Karte einen Hinweis zeigen. Er MUST die fehlende Entität nennen, falls eine konfiguriert ist, auf die AVM-Integration verweisen und die Karte `custom:fritz-thermostat-card` als Weg ohne AVM-Integration nennen. Die Karte MUST in diesem Fall weder eine andere Klima-Entität noch einen eigenen Regler zeigen.

#### Scenario: AVM-Integration fehlt
- **WHEN** die Karte `entity: climate.bad` nennt, diese Entität aber nicht existiert
- **THEN** zeigt die Karte einen Hinweis mit `climate.bad`, dem Namen *FRITZ!SmartHome* und `custom:fritz-thermostat-card` statt der Thermostat-Karte

### Requirement: Nicht verfügbare Klima-Entität
Ist die Klima-Entität vorhanden, aber nicht verfügbar, MUST die Karte das Verhalten der Thermostat-Karte zeigen. Das Symbol MUST trotzdem den Wochenplan öffnen, wenn ein Sensor *Zeitplan* zugeordnet ist.

#### Scenario: Box kurz nicht erreichbar
- **WHEN** die Klima-Entität der AVM-Integration `unavailable` ist und ein Sensor *Zeitplan* zugeordnet ist
- **THEN** zeigt die Thermostat-Karte ihren Zustand „nicht verfügbar“, und das Symbol öffnet den Wochenplan

### Requirement: Sprache und Darstellung
Alle eigenen Texte der Karte (Beschriftung des Symbols, Hinweise, Editor, Dialog) MUST auf Deutsch erscheinen, wenn die Sprache des Nutzers Deutsch ist, sonst auf Englisch. Symbol und Dialog MUST die Farben des aktiven Themes nutzen. Auf Handy-Breite (unter 600 Pixel) MUST der Dialog die ganze Fläche einnehmen und ohne waagrechtes Scrollen der Seite bedienbar sein.

#### Scenario: Handy
- **WHEN** der Dialog auf einem Handy mit 360 Pixel Breite geöffnet wird
- **THEN** füllt er den Bildschirm, und Raster, Temperaturen und Urlaub sind ohne waagrechtes Scrollen bedienbar

#### Scenario: Englische Oberfläche
- **WHEN** der Nutzer Englisch eingestellt hat
- **THEN** heißt die Beschriftung des Symbols „Weekly schedule“

### Requirement: Verlassen der Ansicht mit offenem Dialog
Verlässt der Nutzer die Ansicht, während der Dialog offen ist, MUST die Karte den Dialog schließen. Nach der Rückkehr MUST das Kalender-Symbol ihn wieder öffnen. Ungespeicherte Änderungen MUST dabei wie beim normalen Schließen erhalten bleiben.

#### Scenario: Zurück-Taste
- **WHEN** der Dialog offen ist, der Nutzer mit der Zurück-Taste zu einer anderen Ansicht wechselt und wieder zurückkehrt
- **THEN** ist der Dialog geschlossen, und ein Tipp auf das Kalender-Symbol öffnet ihn über dem Dashboard

#### Scenario: Ungespeicherte Änderungen
- **WHEN** im Dialog ein Block verschoben, die Ansicht verlassen und wieder geöffnet wird, ohne die Seite neu zu laden
- **THEN** markiert das Symbol die ungespeicherten Änderungen, und der Dialog zeigt den verschobenen Block

### Requirement: Höhe im Abschnitts-Layout
Die Karte MUST im Abschnitts-Layout innerhalb der ihr zugewiesenen Höhe bleiben, vom ersten Anzeigen an und nach Zustandsänderungen, und darf keine benachbarte Karte überdecken.

#### Scenario: Antippen
- **WHEN** die Karte im Abschnitts-Layout auf einem schmalen Bildschirm angetippt wird und sich ein Zustand ändert
- **THEN** ragt sie nicht in den Abschnitt darunter

#### Scenario: Mit Hinweistext
- **WHEN** die Karte den Hinweis anzeigt, dass ein Eintrag in `schedule_entity` kein Sensor *Zeitplan* ist
- **THEN** liegen Hinweis und Thermostatkarte innerhalb der Höhe, und die Knöpfe der Thermostatkarte bleiben sichtbar

### Requirement: Zuordnung nach einem Verbindungsfehler
Lassen sich die Angaben für die Zuordnung über die AIN nicht lesen, MUST die Karte es ohne Neuladen der Seite erneut versuchen, höchstens alle 10 Sekunden.

#### Scenario: Verbindung kurz unterbrochen
- **WHEN** das Lesen der Entitäts-Angaben beim Laden scheitert und die Gerätenamen nicht übereinstimmen
- **THEN** ist das Kalender-Symbol gesperrt und wird benutzbar, sobald ein späterer Versuch gelingt

### Requirement: Verdeckte Bildschirmränder
Zeichnet die App unter Status- oder Navigationsleiste, MUST der Dialog mit Titel, Schließen-Knopf und Inhalt außerhalb der verdeckten Ränder liegen.

#### Scenario: Handy mit Statusleiste
- **WHEN** der Dialog in der App auf dem Handy geöffnet wird
- **THEN** liegen Titel und Schließen-Knopf vollständig unter der Statusleiste
