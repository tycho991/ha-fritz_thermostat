<img src="custom_components/fritzbox_thermostat_presets/brand/icon.png" alt="" width="96" align="right">

# Thermostat Presets for Fritzbox

[![In Home Assistant öffnen und dieses Repository im Marketplace (HACS) anzeigen.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tombrain&repository=fritzbox-thermostat-presets&category=integration)

🇬🇧 [English documentation](README.md)

Eine Home-Assistant-Integration, mit der du die **Komfort-Temperatur** und die
**Eco-Temperatur** (Absenktemperatur) deiner FRITZ!DECT-Heizkörperregler an der Fritzbox ändern kannst.

Die mitgelieferte AVM-FRITZ!SmartHome-Integration kann nur die aktuelle Solltemperatur setzen.
Komfort- und Eco-Temperatur, die der Zeitplan des Thermostats verwendet, lassen sich sonst
nur in der Fritzbox-Oberfläche ändern. Diese Integration stellt sie als Entitäten bereit, damit
du sie in Dashboards, Skripten und Automationen nutzen kannst.

> **Hinweis:** Dies ist ein unabhängiges Community-Projekt. Es steht in keiner Verbindung zu
> AVM / FRITZ! und wird von dort weder unterstützt noch empfohlen. FRITZ!, FRITZ!Box und
> FRITZ!DECT sind Marken der jeweiligen Inhaber.

## Funktionen

- Zwei Entitäten pro Thermostat: **Komfort-Temperatur** und **Eco-Temperatur**
  (8–28 °C, 0,5-°C-Schritte)
- Aktionen zum **Lesen und Ersetzen des Wochenplans**, der auf der Fritzbox gespeichert ist
- Sensor **Zeitplan** (aktuelle Phase, Plan, nächster Wechsel) und Schalter **Zeitplan aktiv**
- **Urlaub und Abwesenheit** mit Aktionen, Binary Sensor **Urlaub aktiv** und Entität
  **Urlaubstemperatur**; beendete Urlaube werden automatisch gelöscht
- **Thermostat-Karte** fürs Dashboard: Wochenplan, Temperaturen und Urlaub je Raum bearbeiten;
  im Wochenplan sind heute und die aktuelle Uhrzeit markiert
- **Thermostat-Karte mit Regler**: die Thermostat-Karte von Home Assistant für FRITZ!SmartHome mit
  einem Symbol, das den Wochenplan des Raums öffnet
- Nutzt die offizielle, dokumentierte
  [FRITZ! Smart Home REST-API](https://fritz.support/resources/SmarthomeRestApiFRITZOS82.html)
- Einrichtung über die Oberfläche, kein YAML nötig; später angemeldete Thermostate erscheinen von selbst
- Lokale Abfrage alle 60 Sekunden, keine Cloud
- Erneute Anmeldung, wenn sich das Passwort ändert
- Diagnosedaten für Fehlerberichte
- Deutsch und Englisch

## Voraussetzungen

| | |
|---|---|
| Fritzbox | FRITZ!OS **8.20** oder neuer |
| Thermostate | FRITZ!DECT 301 (getestet; von der Fritzbox als FRITZ!Smart Thermo 301 gemeldet); 302 und andere Thermostate, die die REST-API kennt, sollten funktionieren |
| Home Assistant | 2025.3 oder neuer |
| Fritzbox-Benutzer | Rechte **Smart Home** und **FRITZ!Box Einstellungen** |

### Fritzbox-Benutzer anlegen

1. Fritzbox-Oberfläche öffnen (http://fritz.box).
2. **System → FRITZ!Box-Benutzer → Benutzer hinzufügen**.
3. Namen wählen (z. B. `homeassistant`) und ein sicheres Passwort vergeben.
4. Die Rechte **Smart Home** und **FRITZ!Box Einstellungen** aktivieren.
   Das zweite Recht verlangt die REST-API zum *Ändern* von Thermostat-Einstellungen.
   Zum Lesen reicht **Smart Home**.
5. Übernehmen.

## Installation

### Über den Marketplace (empfohlen, ab Home Assistant 2026.11)

Seit Home Assistant 2026.11 ist HACS als **Marketplace** eingebaut.

1. **Einstellungen → Marketplace** öffnen und oben rechts **Aus Link hinzufügen** wählen.
2. `https://github.com/tombrain/fritzbox-thermostat-presets` eingeben und **Hinzufügen** wählen. Falls nach dem Typ gefragt wird,
   **Integration** wählen. Beim ersten Mal bittet der Marketplace darum, GitHub zu verbinden: Er
   zeigt einen Code, den du auf GitHub bestätigst.
3. **Thermostat Presets for Fritzbox** öffnen und herunterladen.
4. Home Assistant neu starten.

Updates erscheinen danach wie bei jedem anderen Marketplace-Repository als Update-Entität.

### Über HACS (Home Assistant vor 2026.11)

1. In HACS das Menü (⋮) → **Benutzerdefinierte Repositories** öffnen.
2. `https://github.com/tombrain/fritzbox-thermostat-presets` mit dem Typ **Integration** hinzufügen.
3. Nach **Thermostat Presets for Fritzbox** suchen und herunterladen.
4. Home Assistant neu starten.

### Manuell

1. Den Ordner `custom_components/fritzbox_thermostat_presets` in den Ordner
   `custom_components` deiner Home-Assistant-Konfiguration kopieren.
   Bei Home Assistant OS geht das z. B. mit der Samba- oder File-Editor-App (früher Add-on).
2. Home Assistant neu starten.

## Einrichtung

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen**.
2. Nach **Thermostat Presets for Fritzbox** suchen.
3. Eingeben:
   - **Host**: `fritz.box` oder die IP-Adresse deiner Fritzbox
   - **Benutzername** und **Passwort** des oben angelegten Fritzbox-Benutzers

Jedes Thermostat erscheint als Gerät mit zwei Entitäten im Bereich **Konfiguration**.

## Verwendung

### Entitäten

| Entität | Bedeutung |
|---|---|
| `number.<thermostat>_komfort_temperatur` | Komfort-Temperatur (Heizzeiten im Zeitplan) |
| `number.<thermostat>_eco_temperatur` | Eco-Temperatur (Absenkzeiten im Zeitplan) |
| `sensor.<thermostat>_zeitplan` | Aktuelle Phase des Wochenplans: Komfort, Absenkung oder Aus |
| `switch.<thermostat>_zeitplan_aktiv` | Schaltet den Wochenplan ein oder aus |
| `binary_sensor.<thermostat>_urlaub_aktiv` | An, solange ein Urlaubszeitraum der Fritzbox läuft |
| `number.<thermostat>_urlaubstemperatur` | Urlaubstemperatur für alle Urlaubszeiträume |

Die Entitäts-IDs hängen vom Namen des Thermostats und von der Sprache ab, die Home Assistant
bei der Einrichtung hatte. Mit englischer Oberfläche heißen sie z. B.
`number.wohnzimmer_comfort_temperature`, `number.wohnzimmer_eco_temperature`,
`sensor.wohnzimmer_schedule`, `switch.wohnzimmer_schedule_active`,
`binary_sensor.wohnzimmer_holiday_active` und `number.wohnzimmer_holiday_temperature`.

Ein Thermostat, das du anmeldest, während Home Assistant läuft, bekommt mit der nächsten Abfrage
sein Gerät und seine Entitäten, ohne Neuladen; ebenso, wenn du sein Gerät löschst und es neu
anmeldest. Werte, die du an den Temperatur-Entitäten setzt, werden auf 0,5 °C gerundet.

### Dashboard-Karte

```yaml
type: entities
title: Heizung Wohnzimmer
entities:
  - entity: number.wohnzimmer_komfort_temperatur
  - entity: number.wohnzimmer_eco_temperatur
```

### Thermostat-Karte

> 📖 **[Anleitung mit Bildern](docs/cards.de.md)**: beide Karten, Nutzung mit FRITZ!SmartHome und Gruppen von Reglern.

Die Integration bringt eine eigene Dashboard-Karte mit. Sie zeigt Wochenplan, Temperaturen und
Urlaub jeweils eines Raums und schreibt über die Aktionen und Entitäten der Integration. Ein
Ressourcen-Eintrag oder ein eigener Download im Marketplace oder in HACS ist nicht nötig: Nach der Installation und einem
Neustart von Home Assistant fügst du die Karte im Dashboard-Editor hinzu (**Karte hinzufügen →
FRITZ!DECT Thermostat**) oder per YAML:

```yaml
type: custom:fritz-thermostat-card
entities:                      # Zeitplan-Sensoren; weglassen für alle Thermostate
  - sensor.wohnzimmer_zeitplan
  - sensor.buero_zeitplan
```

![Thermostat-Karte](assets/card.de.png)

- **Status:** aktuelle Phase und nächster Wechsel. Antippen von **Zeitplan aktiv** schaltet den
  Plan ein oder aus, der Chip **Urlaub** öffnet den Reiter Urlaub.
- **Temperaturen:** Komfort, Eco und Urlaub. Ein neuer Wert wird gesendet, wenn du das Feld
  verlässt oder Enter drückst.
- **Wochenplan:** Komfort-Blöcke ziehen, um sie zu verschieben, an den Rändern ziehen, um Beginn
  oder Ende zu ändern (15-Minuten-Raster). Doppelklick auf eine freie Stelle oder **+** legt einen
  Block von einer Stunde an, **⧉** kopiert einen Tag auf andere. Ein ausgewählter Block zeigt Beginn
  und Ende als Felder und lässt sich löschen. Per Tastatur: Pfeiltasten verschieben den Block mit
  Fokus, Umschalt + Pfeiltasten ändern sein Ende, Entf löscht ihn. Die Karte prüft die Regeln der
  Fritzbox schon beim Bearbeiten (15-Minuten-Raster, keine Überschneidung, höchstens 4 Wechsel je
  Tag und Art, mindestens ein Komfort-Block) und gibt erst dann **Speichern** frei. Beim Speichern
  lässt sich derselbe Plan auch auf weitere Räume der Karte schreiben.
- **Urlaub:** Liste der geplanten Zeiträume mit **Entfernen**, **Jetzt abwesend bis …** (bei
  laufendem Urlaub **Abwesenheit beenden**) und ein Formular für einen Urlaub mit Beginn und Ende
  (Datum und volle Stunde) und optionaler Temperatur. Beides lässt sich auf alle Räume der Karte
  anwenden.
- **Verknüpfte Räume:** Mit `linked: true` behandelt die Karte alle ihre Räume wie einen, etwa die
  beiden Regler eines Zimmers. Sie zeigt Plan und Werte des ersten Raums unter der Überschrift
  `title` (sonst die Raumnamen), und jede Änderung geht an alle Räume: Plan, Komfort- und
  Eco-Temperatur, Zeitplan-Schalter, Urlaub und Abwesenheit. Unterscheiden sich die Räume, nennt ein
  Hinweis, worin.

```yaml
type: custom:fritz-thermostat-card
title: Bad
linked: true
entities:
  - sensor.bad_links_zeitplan
  - sensor.bad_rechts_zeitplan
```

Die Karte folgt der Sprache deines Benutzerprofils (Deutsch oder Englisch) und der Zeitzone von
Home Assistant und funktioniert im hellen und dunklen Theme und auf dem Handy.

### Thermostat-Karte mit Regler

> 📖 **[Anleitung mit Bildern](docs/cards.de.md)**: beide Karten, Nutzung mit FRITZ!SmartHome und Gruppen von Reglern.

Wer zusätzlich die AVM-Integration **FRITZ!SmartHome** (`fritzbox`, Teil von Home Assistant)
nutzt, bekommt eine zweite Karte, die deren runde Thermostat-Karte mit dem Wochenplan verbindet. Sie
zeigt die Thermostat-Karte von Home Assistant für eine Klima-Entität von FRITZ!SmartHome
unverändert, mit einem kleinen Kalender-Symbol oben links. Das Symbol öffnet die oben beschriebene
Thermostat-Karte für genau dieses Thermostat in einem Dialog: Wochenplan, Temperaturen und Urlaub.

```yaml
type: custom:fritz-thermostat-dial
entity: climate.buero                      # Klima-Entität von FRITZ!SmartHome
schedule_entity: sensor.buero_zeitplan     # optional, siehe unten
name: Büro                                 # optional; weitere Optionen gehen an die Thermostat-Karte
```

![Thermostat-Karte mit Regler](assets/dial.de.png)

- **Voraussetzung:** Die Klima-Entität kommt von FRITZ!SmartHome. Ohne sie zeigt die Karte nur
  einen Hinweis; diese Integration braucht FRITZ!SmartHome nicht, nimm dann
  `custom:fritz-thermostat-card`.
- **Wochenplan finden:** Ohne `schedule_entity` sucht die Karte den Sensor *Zeitplan* desselben
  Thermostats über die AIN (FRITZ!SmartHome nutzt die AIN als eindeutige ID der Klima-Entität),
  danach über denselben Gerätenamen. Passt keiner oder mehr als einer, ist das Symbol gesperrt und
  sagt das; setze dann `schedule_entity`.
- **Gruppen:** `entity` darf auch eine Klima-Gruppe aus Reglern von FRITZ!SmartHome sein, etwa aus
  [Climate Group Helper](https://github.com/bjrnptrsn/climate_group_helper). Die Karte liest die
  Mitglieder aus dem Attribut `entity_id` oder `member_entities` (Climate Group Helper) und sucht für jedes den Wochenplan. Der Dialog zeigt dann
  einen Plan für alle Mitglieder (`linked: true`, siehe oben): Speichern schreibt ihn auf jedes
  Mitglied. Fehlt einem Mitglied der Sensor *Zeitplan*, ist das Symbol gesperrt; `schedule_entity`
  nimmt dann auch eine Liste. Halte die Pläne der Mitglieder gleich, sonst sieht eine Gruppe, die
  Änderungen zwischen ihren Mitgliedern spiegelt, unterschiedliche Schaltzeiten.
- **Dialog:** Er schließt über ✕, Escape oder einen Tipp daneben und füllt auf dem Handy den
  Bildschirm. Ungespeicherte Änderungen am Plan bleiben erhalten, solange die Seite offen ist, und
  das Symbol zeigt einen Punkt.
- Alle Schlüssel außer `entity` und `schedule_entity` (zum Beispiel `name`,
  `show_current_as_primary`, `features`) gehen an die Thermostat-Karte. Hinzufügen geht im
  Dashboard-Editor (**Karte hinzufügen → FRITZ!DECT Thermostat (Regler)**); der visuelle Editor
  bietet die drei Felder, mit den Klima-Entitäten von FRITZ!SmartHome und Gruppen daraus.

### Aktion

```yaml
action: number.set_value
target:
  entity_id: number.wohnzimmer_komfort_temperatur
data:
  value: 21.5
```

### Beispiel-Automation: Komfort an kalten Tagen erhöhen

```yaml
automation:
  - alias: "Komfort-Temperatur bei Frost erhöhen"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.aussentemperatur
        below: 0
    actions:
      - action: number.set_value
        target:
          entity_id: number.wohnzimmer_komfort_temperatur
        data:
          value: 22.5

  - alias: "Komfort-Temperatur normal"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.aussentemperatur
        above: 3
    actions:
      - action: number.set_value
        target:
          entity_id: number.wohnzimmer_komfort_temperatur
        data:
          value: 21.5
```

### Wochenplan

Der Wochenplan eines Thermostats ist auf der Fritzbox gespeichert und läuft auch weiter, wenn
Home Assistant aus ist. Zwei Aktionen lesen und ersetzen ihn. Als Ziel taugen das
Thermostat-Gerät, ein Bereich oder eine Entität des Thermostats (z. B. seine Komfort-Temperatur).

Ein Plan nennt die **Komfort-Fenster** je Wochentag; den Rest der Woche gilt die
Eco-Temperatur:

```yaml
action: fritzbox_thermostat_presets.get_schedule
target:
  entity_id: number.wohnzimmer_komfort_temperatur
response_variable: plan
```

```yaml
# Antwort
thermostats:
  <device_id>:
    name: Wohnzimmer
    enabled: true          # false, wenn der Zeitplan in der Fritzbox ausgeschaltet ist
    schedule:
      monday: ["06:00-08:00", "17:00-22:00"]
      tuesday: ["06:00-08:00", "17:00-22:00"]
      wednesday: ["06:00-08:00", "17:00-22:00"]
      thursday: ["06:00-08:00", "17:00-22:00"]
      friday: ["06:00-08:00", "15:00-23:00"]
      saturday: ["08:00-23:00"]
      sunday: ["08:00-22:00"]
```

`set_schedule` ersetzt den kompletten Plan jedes Ziels und schaltet den Zeitplan ein:

```yaml
action: fritzbox_thermostat_presets.set_schedule
target:
  area_id: wohnzimmer
data:
  schedule:
    monday: ["06:00-08:00", "17:00-22:00"]
    tuesday: ["06:00-08:00", "17:00-22:00"]
    wednesday: ["06:00-08:00", "17:00-22:00"]
    thursday: ["06:00-08:00", "17:00-22:00"]
    friday: ["06:00-08:00", "22:00-01:00"]   # bis Samstag 01:00
    saturday: ["08:00-23:00"]
    sunday: []                               # ganztags Eco
response_variable: sicherung
```

Regeln (werden geprüft, bevor etwas an die Fritzbox geht):

- Alle sieben Wochentage sind Pflicht; eine leere Liste bedeutet ganztags Eco.
- Zeiten im 15-Minuten-Raster, Format `HH:MM-HH:MM`, `24:00` ist als Ende erlaubt.
- Ein Fenster, dessen Ende vor dem Beginn liegt, reicht in den Folgetag (Sonntag in den Montag).
- Fenster dürfen sich nicht überschneiden; aneinandergrenzende Fenster werden zusammengefasst.
- Höchstens 4 Wechsel auf Komfort und 4 Wechsel auf Eco pro Tag.
- Mindestens ein Komfort-Fenster pro Woche.

Beim Lesen werden Fenster an Mitternacht geteilt (`22:00-24:00` am einen, `00:00-01:00` am
nächsten Tag). Die Ausgabe von `get_schedule` lässt sich unverändert an `set_schedule`
übergeben, etwa um einen Plan auf ein anderes Thermostat zu kopieren.

Der vorherige Plan kommt als `previous.<device_id>` zurück und steht im Log. Zurückspielen
geht, indem man `sicherung.previous.<device_id>.schedule` wieder an `set_schedule` übergibt.
Komfort- und Eco-Temperatur ändern diese Aktionen nicht.

Scheitert eines von mehreren Thermostaten, werden die übrigen trotzdem gelesen bzw. geschrieben.
`get_schedule` nennt die gescheiterten dann unter `failed.<device_id>` (`name`, `error`).
`set_schedule` macht das ebenso, wenn eine Antwort angefordert ist und mindestens ein Plan
geschrieben wurde, damit `previous` nicht verloren geht. **Prüfe dann `sicherung.failed`:** Die
Aktion bricht deine Automation nicht ab. Ohne Antwort schlägt sie mit einer Meldung fehl, die die
Thermostate nennt.
Ein als Gerät oder Entität genanntes Thermostat, das die Fritzbox nicht meldet, gilt als gescheitert;
eines, das nur zu einem Zielbereich oder Label gehört, wird übersprungen und im Log genannt.

Scheitert das Schreiben, etwa mit einer Zeitüberschreitung, kann die Fritzbox den neuen Plan trotzdem
übernommen haben. Der alte steht dann unter `failed.<device_id>.previous` und als Warnung im Log.

#### Sensor und Schalter für den Zeitplan

`sensor.<thermostat>_zeitplan` zeigt, welche Phase der Plan gerade vorsieht:

| Zustand | Angezeigt | Bedeutung |
|---|---|---|
| `comfort` | Komfort | Innerhalb eines Komfort-Fensters |
| `eco` | Absenkung | Außerhalb der Komfort-Fenster |
| `off` | Aus | Der Plan ist ausgeschaltet (manuelle Steuerung am Thermostat) |

In Automationen und Vorlagen gelten die Werte der ersten Spalte.

| Attribut | Inhalt |
|---|---|
| `schedule` | Komfort-Fenster je Wochentag im Format von `get_schedule`; auch bei ausgeschaltetem Plan, solange die Fritzbox ihn behält |
| `next_change` | Zeitpunkt des nächsten Wechsels mit Zeitzone; leer bei ausgeschaltetem Plan oder dauerhaftem Komfort |
| `next_phase` | Phase nach `next_change`: `comfort` oder `eco` |
| `fritzbox_group` | Name der Fritzbox-Gruppe, zu der das Thermostat gehört; leer ohne Gruppe (siehe [Fritzbox-Gruppen](#fritzbox-gruppen)) |

Der Sensor wechselt zu den Schaltzeiten selbstständig und wartet nicht auf die nächste Abfrage
der Fritzbox. Den Plan selbst liest die Integration alle 10 Minuten und direkt nach
`set_schedule`.

`switch.<thermostat>_zeitplan_aktiv` ist an, solange die Fritzbox den Wochenplan ausführt
(`timerMode: weekly`). Ausschalten setzt den Timer auf `disabled`: Das Thermostat behält seine
aktuelle Temperatur, bis man sie am Gerät ändert. Komfort- und Eco-Temperatur, Urlaub und
Sommerzeitraum bleiben unverändert.

Home Assistant merkt sich je Thermostat den zuletzt gelesenen gültigen Plan, auch über
Neustarts. Beim Einschalten schickt es den Plan, den die Fritzbox noch hat. Hat die Fritzbox ihn
beim Ausschalten verworfen, schreibt es den gemerkten Plan zurück. Ist keiner bekannt, gibt es
eine Fehlermeldung, und man setzt den Plan mit `set_schedule`. Die gemerkten Pläne stehen in den
Diagnosedaten und werden beim Entfernen der Integration gelöscht.

Einschränkungen:

- Der Sensor zeigt die Phase **laut Plan**, nicht den tatsächlichen Zustand des Thermostats.
  Urlaub, Sommerzeitraum, eine manuelle Änderung am Gerät, ein offenes Fenster oder Boost
  berücksichtigt er nicht.
- Die Phase wird in der Zeitzone von Home Assistant berechnet. Sie muss mit der Zeitzone der
  Fritzbox übereinstimmen.

### Urlaub und Abwesenheit

Die Fritzbox speichert je Thermostat bis zu 4 Urlaubszeiträume und führt sie selbst aus, auch
wenn Home Assistant nicht läuft: Während eines Urlaubs hält das Thermostat die
Urlaubstemperatur statt des Wochenplans. Vier Aktionen ändern diese Zeiträume; wie die
Wochenplan-Aktionen nehmen sie Geräte, Bereiche oder Entitäten als Ziel und ändern jedes
Thermostat für sich.

| Aktion | Wirkung |
|---|---|
| `set_holiday` | Fügt einen Zeitraum von `start` bis `end` hinzu, optional mit `temperature` |
| `start_absence` | Urlaub ab der aktuellen vollen Stunde bis `until` (Zeitpunkt oder Datum); läuft schon ein Urlaub, wird stattdessen sein Ende verschoben |
| `end_absence` | Entfernt den laufenden Zeitraum, z. B. bei früherer Rückkehr; andere Zeiträume bleiben |
| `clear_holidays` | Löscht alle Zeiträume, nur die, die am Datum `start` beginnen, oder mit Uhrzeit (`2027-02-10 08:00:00`) nur den, der genau dann beginnt |

Beginn und Ende sind volle Stunden. Ein Datum ohne Uhrzeit gilt bis zum Ende dieses Tages,
`end: "2027-01-03"` also bis 4. Januar 00:00.

```yaml
# Alle fahren in den Urlaub: abwesend bis einschließlich 28. Dezember
action: fritzbox_thermostat_presets.start_absence
target:
  area_id: wohnung
data:
  until: "2026-12-28"
  temperature: 16
```

```yaml
# Früher zurück
action: fritzbox_thermostat_presets.end_absence
target:
  area_id: wohnung
```

```yaml
action: fritzbox_thermostat_presets.set_holiday
target:
  entity_id: number.wohnzimmer_komfort_temperatur
data:
  start: "2026-12-20 08:00:00"
  end: "2027-01-03"
```

**Urlaubstemperatur:** Die Fritzbox kennt je Thermostat eine Urlaubstemperatur für alle seine
Zeiträume. `temperature` setzt sie; ohne Angabe bleibt die auf der Fritzbox hinterlegte. Die
Fritzbox vergisst die Temperatur, sobald ein Thermostat keine Zeiträume mehr hat. Home Assistant
merkt sich deshalb die letzte und nutzt sie für den nächsten Urlaub. Der allererste Urlaub eines
Thermostats braucht eine Temperatur.

**Prüfung vor dem Senden:** Die Aktionen lehnen ab, ohne etwas zu schreiben: einen fünften
Zeitraum, sich überschneidende Zeiträume, einen Zeitraum im aktiven Sommerzeitraum des
Thermostats, Beginn oder Ende nicht zur vollen Stunde, ein Ende, das nicht in der Zukunft
liegt, Zeiträume von einem Jahr oder länger oder mit Ende mehr als ein Jahr voraus und
Temperaturen außerhalb von 8–28 °C oder nicht in 0,5er-Schritten. Verletzt eines von mehreren
Zielen eine Regel, wird kein Thermostat geändert. Die vorherigen Zeiträume stehen im Log.

**Nicht erreichbare Thermostate:** Ein als Gerät oder Entität genanntes Thermostat, das die
Fritzbox nicht meldet, lässt die Aktion mit seinem Namen fehlschlagen, nachdem die anderen geändert
wurden. Eines, das nur zu einem Zielbereich oder Label gehört, wird übersprungen und im Log genannt.

**Beendete Zeiträume werden gelöscht:** Die Fritzbox speichert Urlaube ohne Jahreszahl und
löscht sie nach dem Ende nicht, der Weihnachtsurlaub vom letzten Jahr würde also erneut
greifen. Home Assistant merkt sich deshalb, zu welchem Jahr jeder Zeitraum gehört, und löscht
beendete Zeiträume bei der nächsten Abfrage (alle 10 Minuten) von der Fritzbox, auch nach einem
Neustart. Einen Zeitraum, den Home Assistant zum ersten Mal sieht, ordnet es als laufend oder
bevorstehend ein: Ein in der Fritzbox-Oberfläche eingetragener Urlaub, der schon vorbei war,
während Home Assistant aus war, gilt als nächstjährig und bleibt, bis man ihn mit
`clear_holidays` löscht.

`binary_sensor.<thermostat>_urlaub_aktiv` ist an, solange die Fritzbox einen laufenden Urlaub
meldet (`isHolidayActive`, Abfrage alle 60 Sekunden). Seine Attribute:

| Attribut | Inhalt |
|---|---|
| `periods` | Urlaubszeiträume des Thermostats nach Beginn sortiert, je mit `start` und `end` (Zeit mit Zeitzone und dem Jahr, das Home Assistant zugeordnet hat); `null`, solange das Thermostat nicht lesbar ist |
| `temperature` | Auf der Fritzbox hinterlegte Urlaubstemperatur, leer ohne Zeiträume oder solange das Thermostat nicht lesbar ist |

`number.<thermostat>_urlaubstemperatur` zeigt die Urlaubstemperatur der Fritzbox oder, wenn das
Thermostat keine Zeiträume hat, die gemerkte. Setzen ändert die Temperatur aller Zeiträume; ohne
Zeiträume wird nichts gesendet und der Wert für den nächsten Urlaub genutzt.

Urlaube ändern braucht wie der Wochenplan das Recht **FRITZ!Box Einstellungen**. Die Zeiten
werden in der Zeitzone von Home Assistant umgerechnet; sie muss dieselbe sein wie die der
Fritzbox.

### Fritzbox-Gruppen

Thermostatgruppen der Fritzbox werden in Home Assistant **keine** Geräte. Geräte, die ältere
Versionen für Gruppen angelegt haben, entfernt die Integration beim Start. Jedes Thermostat in
einer Gruppe bleibt ein eigenes Gerät mit allen Entitäten, und Aktionen und Schalter lesen und
schreiben nur den Timer dieses Thermostats.

Die Fritzbox führt für eine Gruppe und für jedes Mitglied einen eigenen Timer, und das
Thermostat heizt nach seinem eigenen. Die Fritzbox-Oberfläche zeigt und bearbeitet aber den
Plan der **Gruppe**: Nach `set_schedule` auf ein Mitglied zeigt sie weiter den alten Plan, und
Speichern der Gruppe dort schreibt vermutlich den Plan der Gruppe zurück auf die Mitglieder. Das
Attribut `fritzbox_group` am Sensor zeigt, dass ein Thermostat in einer Gruppe steckt. Wer die
Pläne in Home Assistant pflegt, löscht die Gruppen am besten in der Fritzbox und nutzt
stattdessen Bereiche: Eine Aktion mit einem Bereich als Ziel schreibt alle Thermostate darin:

```yaml
action: fritzbox_thermostat_presets.set_schedule
target:
  area_id: wohnzimmer
data:
  schedule:
    monday: ["06:00-08:00", "17:00-22:00"]
    tuesday: ["06:00-08:00", "17:00-22:00"]
    wednesday: ["06:00-08:00", "17:00-22:00"]
    thursday: ["06:00-08:00", "17:00-22:00"]
    friday: ["06:00-08:00", "17:00-23:00"]
    saturday: ["08:00-23:00"]
    sunday: ["08:00-22:00"]
```

Ein Gerät, das die Fritzbox nicht mehr meldet (gelöschtes Thermostat oder gelöschte Gruppe),
bleibt nicht verfügbar und lässt sich auf seiner Geräteseite über **Löschen** entfernen.

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| *Anmeldung fehlgeschlagen oder fehlende Benutzerrechte* bei der Einrichtung | Benutzername und Passwort prüfen. Der Benutzer braucht das Recht **Smart Home**. |
| *Verbindung fehlgeschlagen* | Host prüfen, statt `fritz.box` die IP-Adresse versuchen. FRITZ!OS muss 8.20 oder neuer sein, ältere Versionen haben die REST-API nicht. |
| *Zugriff verweigert … benötigt das Recht 'FRITZ!Box Einstellungen'* beim Ändern | Dem Fritzbox-Benutzer das Recht **FRITZ!Box Einstellungen** geben. |
| *Die FRITZ!Box hat Benutzername oder Passwort abgelehnt* | Passwort oder Benutzer haben sich geändert. Melde dich in der Integration neu an (**Einstellungen → Geräte & Dienste**). |
| *Die Fritzbox nimmt nach Fehlversuchen eine Zeit lang keine Anmeldung an* | Die Fritzbox sperrt Anmeldungen nach falschen Passwörtern, auch von anderen Geräten. Kurz warten und erneut versuchen. |
| Eine Aktion meldet ein Thermostat als *not available* | Die Fritzbox meldet es nicht mehr, oder es gehört zu einer zweiten Fritzbox, deren Eintrag nicht geladen ist. Thermostat in der Fritzbox prüfen oder sein Gerät löschen, wenn es weg ist. |
| Ändern eines Werts schlägt fehl | Ist für das Thermostat in der Fritzbox eine **Temperaturgrenze** eingestellt, werden Werte außerhalb davon möglicherweise abgelehnt. |
| Wert in Home Assistant geändert, aber das Thermostat-Display zeigt noch den alten | Die Fritzbox überträgt den neuen Wert beim nächsten Funkkontakt des Thermostats; das kann einige Minuten dauern. |
| Thermostat erscheint doppelt | Diese Integration legt eigene Geräte an, getrennt von der AVM-FRITZ!SmartHome-Integration. |

### Die Fritzbox antwortet nicht

Kurze Ausfälle (Neustart der Fritzbox, Firmware-Update, unterbrochene Verbindung) fallen nicht auf:
die Entitäten behalten ihre letzten Werte. Sie werden **nicht verfügbar**, wenn die Fritzbox
länger als 10 Minuten nicht geantwortet hat (Komfort-/Eco-Temperatur, *Urlaub aktiv*) oder länger
als 25 Minuten (Zeitplan, *Zeitplan aktiv*, Urlaubstemperatur, je Thermostat), damit Automationen
sich nicht auf alte Werte verlassen. Mit der ersten Antwort der Fritzbox sind sie wieder da. Im Log
steht eine Warnung zu Beginn und eine Meldung am Ende eines Ausfalls. Anfragen an die Fritzbox
laufen nacheinander, eine abgelaufene Sitzung wird so einmal erneuert.

**Anmeldesperre:** Nach falschen Passwörtern erlaubt die Fritzbox eine Zeit lang keine Anmeldung
(`BlockTime`). Die Integration versucht es in dieser Zeit nicht, behandelt das wie einen kurzen
Ausfall und meldet sich danach von selbst an. Von der Fritzbox abgelehnte Zugangsdaten sendet sie
nicht erneut: Home Assistant fragt dich nach neuen.

### Debug-Protokoll

In der `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.fritzbox_thermostat_presets: debug
```

### Diagnosedaten

**Einstellungen → Geräte & Dienste → Thermostat Presets for Fritzbox → ⋮ → Diagnosedaten herunterladen.**
Benutzername und Passwort werden entfernt, ebenso die Push-Mail-Einstellungen der Geräte. Bitte
diese Datei an Fehlerberichte anhängen.

## Lizenz

[MIT](LICENSE)
