# Dashboard-Karten: Anleitung

🇬🇧 [English guide](cards.md) · zurück zur [README](../README.de.md)

Die Integration bringt zwei Dashboard-Karten für FRITZ!DECT-Thermostate mit. Diese Anleitung
zeigt, wie du sie einrichtest, wie sie mit der AVM-Integration **FRITZ!SmartHome** aus
Home Assistant zusammenarbeiten und wie du mehrere Regler in einem Raum als Gruppe steuerst.

- [Welche Karte brauche ich?](#welche-karte-brauche-ich)
- [Karte hinzufügen](#karte-hinzufügen)
- [Thermostat-Karte](#thermostat-karte)
- [Zusammen mit FRITZ!SmartHome](#zusammen-mit-fritzsmarthome)
- [Regler-Karte](#regler-karte)
- [Gruppen: mehrere Regler in einem Raum](#gruppen-mehrere-regler-in-einem-raum)
- [Fehlerbehebung](#fehlerbehebung)

## Welche Karte brauche ich?

| Karte | Braucht | Zeigt |
|---|---|---|
| **FRITZ!DECT Thermostat** `custom:fritz-thermostat-card` | nur diese Integration | Wochenplan, Komfort-, Eco- und Urlaubstemperatur und Urlaub eines Raums. Den Raum wählst du oben in einer Liste. |
| **FRITZ!DECT Thermostat (Regler)** `custom:fritz-thermostat-dial` | diese Integration **und** FRITZ!SmartHome | Die runde Thermostat-Karte von Home Assistant (Ist- und Solltemperatur, Betriebsart). Ein Kalender-Symbol öffnet die Thermostat-Karte desselben Reglers in einem Dialog. |

Nimm die Regler-Karte, wenn du FRITZ!SmartHome schon nutzt oder die runde Thermostat-Karte mit der
Raumtemperatur sehen willst. Nimm die Thermostat-Karte, wenn du nur diese Integration installiert
hast oder die Pläne mehrerer Räume in einer Karte haben willst.

Beide Karten kommen mit der Integration. Du brauchst keinen Ressourcen-Eintrag und keinen eigenen
Download im Marketplace oder in HACS. Starte Home Assistant nach der Installation oder einem Update
der Integration einmal neu.

## Karte hinzufügen

Öffne ein Dashboard und wähle **✏️ Dashboard bearbeiten → Karte hinzufügen → Nach Karte**. Suche
dann nach `FRITZ!DECT`. Beide Karten erscheinen mit einer Vorschau deiner Regler:

![Kartenauswahl mit beiden Karten](../assets/guide/card-picker.de.png)

Jede Karte hat einen visuellen Editor. Du kannst die Konfiguration auch im Code-Editor schreiben
(**Code-Editor anzeigen**). Die Beispiele in dieser Anleitung sind in YAML.

## Thermostat-Karte

```yaml
type: custom:fritz-thermostat-card
entities:                      # Sensoren Zeitplan; weglassen für alle Thermostate
  - sensor.wohnzimmer_zeitplan
  - sensor.buero_zeitplan
```

| Option | Bedeutung |
|---|---|
| `entities` | Liste der Sensoren **Zeitplan** dieser Integration, einer je Thermostat. Ohne sie zeigt die Karte alle Thermostate, sortiert nach Name. |
| `linked` | `true`: Die Karte behandelt alle ihre Räume als einen. Jede Änderung gilt für alle, siehe [Verknüpfte Räume](#verknüpfte-thermostat-karte-ohne-fritzsmarthome). |
| `title` | Überschrift für verknüpfte Räume. Standard sind die Raumnamen. |

![Thermostat-Karte](../assets/card.de.png)

- **Status:** die aktuelle Phase (Komfort, Absenkung oder Aus) und der nächste Wechsel. Tippe auf
  **Zeitplan aktiv**, um den Wochenplan ein- oder auszuschalten. Der Chip **Urlaub** öffnet den
  Reiter Urlaub.
- **Temperaturen:** Komfort-, Eco- und Urlaubstemperatur. Der neue Wert geht an die Fritzbox,
  wenn du das Feld verlässt oder Enter drückst.
- **Wochenplan:** Die orangen Blöcke sind die Komfort-Zeiten, die übrige Zeit gilt die Absenkung
  (Eco). Ziehe einen Block, um ihn zu verschieben, oder ziehe an einem seiner Ränder, jeweils in
  Schritten von 15 Minuten. Ein Doppelklick auf eine freie Stelle oder **+** legt einen Block von
  einer Stunde an. **⧉** kopiert einen Tag auf andere Tage. Tippe auf einen Block, um Beginn und
  Ende als Felder zu sehen und ihn zu löschen.
- **Heute und jetzt:** Die Zeile des heutigen Tags ist hervorgehoben, und eine Linie zeigt die
  aktuelle Uhrzeit: kräftig am heutigen Tag, blass an den übrigen, mit der Uhrzeit über dem Raster.
  Die Linie rückt jede Minute weiter und stört nie: Blöcke darunter lassen sich wie gewohnt
  antippen und ziehen.
- **Regeln:** Die Karte prüft beim Bearbeiten die Regeln der Fritzbox: 15-Minuten-Raster, keine
  Überschneidungen, höchstens 4 Wechsel je Tag und Art, mindestens ein Komfort-Block. Erst dann
  geht **Speichern**. Beim Speichern kannst du denselben Plan auch für andere Räume der Karte
  schreiben.
- **Urlaub:** die geplanten Zeiträume mit **Entfernen**, **Jetzt abwesend bis …** (während eines
  Urlaubs **Abwesenheit beenden**) und ein Formular für einen neuen Urlaub. Beides kann für alle
  Räume der Karte gelten.

Die Karte folgt der Sprache deines Benutzerprofils (Deutsch oder Englisch) und der Zeitzone von
Home Assistant. Sie funktioniert im hellen und dunklen Theme und auf dem Handy.

## Zusammen mit FRITZ!SmartHome

FRITZ!SmartHome (`fritzbox`) ist die Integration von AVM, die zu Home Assistant gehört. Diese
Integration ersetzt sie nicht, beide ergänzen sich:

| | FRITZ!SmartHome | Thermostat Presets for Fritzbox |
|---|---|---|
| Schnittstelle der Fritzbox | AHA-HTTP-Schnittstelle | Smart-Home-REST-API (ab FRITZ!OS 8.20) |
| Ist-Temperatur, Solltemperatur, Heizen/Aus | ✔ Klima-Entität | – |
| Batterie, offenes Fenster, Tastensperre | ✔ | – |
| Komfort- und Eco-Temperatur ändern | nur lesen | ✔ Number-Entitäten |
| Wochenplan lesen und ändern | nur der nächste Wechsel | ✔ Sensor, Schalter, Aktionen, Karten |
| Urlaub und Abwesenheit | Urlaubsmodus (nur lesen) | ✔ Binärsensor, Number, Aktionen, Karten |
| Gruppen der Fritzbox | nicht unterstützt | ausgeblendet ([warum](#gruppen-der-fritzbox)) |

FRITZ!SmartHome brauchst du nur für die Regler-Karte. Alles andere in dieser Integration
funktioniert ohne sie.

### FRITZ!SmartHome einrichten

1. Oft findet Home Assistant die Fritzbox selbst und zeigt sie unter
   **Einstellungen → Geräte & Dienste** als *Entdeckt* an. Sonst wähle **Integration hinzufügen**
   und suche nach **FRITZ!SmartHome**.
2. Gib den Host (`fritz.box` oder die IP-Adresse), den Benutzernamen und das Passwort eines
   Fritzbox-Benutzers mit dem Recht **Smart Home** ein. Der Benutzer, den du für diese Integration
   angelegt hast, geht auch.
3. Jedes FRITZ!DECT-Gerät erscheint mit seinen Entitäten, ein Thermostat mit einer Klima-Entität
   wie `climate.buero`.

Danach stehen beide Integrationen nebeneinander:

![FRITZ!SmartHome und Thermostat Presets for Fritzbox unter Geräte & Dienste](../assets/guide/integrations.de.png)

### Jeder Regler erscheint zweimal

Jede Integration legt für einen Regler ein eigenes Gerät an. Unter **Einstellungen → Geräte**
steht der Regler deshalb zweimal, einmal je Integration. Das ist so gewollt und schadet nicht:

![Derselbe Regler als Gerät jeder Integration](../assets/guide/devices.de.png)

Tipps:

- Ordne beide Geräte demselben **Bereich** zu. Dann enthalten die Bereichsansicht und Aktionen
  mit dem Bereich als Ziel alle Entitäten des Reglers.
- Beide Integrationen übernehmen den Namen aus der Fritzbox. Benennst du einen Regler in der
  Fritzbox um, folgen beide Gerätenamen (außer du hast das Gerät in Home Assistant umbenannt).
- Die Regler-Karte verbindet die beiden Geräte über die AIN des Reglers. Dafür musst du nichts tun.

### Wie die beiden zusammenspielen

- Die **Solltemperatur** der Klima-Entität (der Regler) ändert die Temperatur sofort. Die Fritzbox
  behält sie bis zum nächsten Wechsel des Wochenplans, danach folgt der Regler wieder dem Plan.
- Die **Komfort-** und **Eco-Temperatur** dieser Integration sind die Temperaturen, auf die der
  Wochenplan schaltet. Die Voreinstellungen *Komfort* und *Eco* der Klima-Entität nutzen dieselben
  Werte.
- Der **Wochenplan** legt fest, wann Komfort und Eco gelten. FRITZ!SmartHome zeigt den nächsten
  Wechsel (zum Beispiel *Nächste geplante Änderungszeit*), diese Integration ändert den Plan.
- Ein neuer Wert kann einige Minuten brauchen, bis er im Display des Reglers steht: Die Fritzbox
  sendet ihn beim nächsten Funkkontakt des Reglers.

## Regler-Karte

```yaml
type: custom:fritz-thermostat-dial
entity: climate.buero                     # Klima-Entität von FRITZ!SmartHome oder eine Gruppe daraus
schedule_entity: sensor.buero_zeitplan    # optional, wird selbst gefunden
name: Büro                                # optional
```

| Option | Bedeutung |
|---|---|
| `entity` | Klima-Entität von FRITZ!SmartHome oder eine [Gruppe](#gruppen-mehrere-regler-in-einem-raum) daraus. Pflicht. |
| `schedule_entity` | Sensor **Zeitplan** dieser Integration. Optional: Die Karte findet ihn selbst. Nimmt auch eine Liste. |
| `name` und alle weiteren Schlüssel | Gehen an die Thermostat-Karte von Home Assistant, zum Beispiel `name`, `show_current_as_primary` oder `features`. |

Die Karte zeigt die Thermostat-Karte von Home Assistant unverändert. Oben links legt sie ein
Kalender-Symbol darüber:

![Regler-Karte für einen Regler und für eine Gruppe](../assets/guide/dial-overview.de.png)

Ein Tipp auf das Symbol öffnet Wochenplan, Temperaturen und Urlaub desselben Reglers in einem
Dialog:

![Dialog der Regler-Karte](../assets/guide/dial-dialog.de.png)

- **Schließen:** mit ✕, Escape oder einem Tipp neben den Dialog. Auf dem Handy füllt der Dialog
  den Bildschirm.
- **Ungespeicherte Änderungen** am Plan bleiben erhalten, solange die Seite offen ist. Das Symbol
  zeigt dann einen Punkt, bis du speicherst oder verwirfst.
- Im Dialog funktioniert alles wie in der [Thermostat-Karte](#thermostat-karte).

### Wie die Karte den Wochenplan findet

Ohne `schedule_entity` sucht die Karte den Sensor **Zeitplan** desselben Reglers:

1. über die **AIN**: FRITZ!SmartHome nutzt die AIN des Reglers als eindeutige ID seiner
   Klima-Entität, und diese Integration nutzt sie als Kennung ihres Geräts;
2. wenn das nicht klappt, über den gleichen **Gerätenamen**. Groß- und Kleinschreibung und
   Leerzeichen am Anfang und Ende zählen dabei nicht.

Passt kein Sensor oder passen mehrere, ist das Symbol gesperrt, und unter der Karte steht ein
Hinweis. Setze dann `schedule_entity`.

### Visueller Editor

Der Editor bietet die Klima-Entitäten von FRITZ!SmartHome und Gruppen daraus an, dazu die Sensoren
Zeitplan dieser Integration. Lass **Sensoren Zeitplan** leer, dann sucht die Karte selbst:

![Visueller Editor der Regler-Karte](../assets/guide/dial-editor.de.png)

## Gruppen: mehrere Regler in einem Raum

Ein Raum mit zwei Heizkörpern hat zwei Regler. Um sie wie einen zu bedienen, gibt es diese Wege:

| Weg | Regler | Wochenplan | Braucht |
|---|---|---|---|
| **Klima-Gruppe** (zum Beispiel [Climate Group Helper](https://github.com/bjrnptrsn/climate_group_helper)) **mit der Regler-Karte** | ein Regler für beide | ein Plan für beide, im Dialog | FRITZ!SmartHome, Climate Group Helper |
| **Thermostat-Karte mit `linked: true`** | – | ein Plan für beide | nur diese Integration |
| Gruppe in der Fritzbox | – | – | nicht unterstützt, [siehe unten](#gruppen-der-fritzbox) |

### Gruppen der Fritzbox

Die Fritzbox kann Regler selbst gruppieren. Das unterstützt keine der beiden Integrationen:
FRITZ!SmartHome zeigt die Gruppen nicht an, und diese Integration blendet sie aus. Die
Fritzbox führt für eine Gruppe einen eigenen Wochenplan. Ihre Oberfläche zeigt den Plan der Gruppe
und schreibt ihn beim Speichern dort vermutlich zurück auf die Mitglieder. Änderungen aus
Home Assistant können dann verloren gehen.

Wenn du die Pläne in Home Assistant pflegst, **lösche die Gruppen in der Fritzbox**
(**Smart Home → Gruppen**) und nimm einen der Wege oben. Die Regler behalten ihre Einstellungen.

### Klima-Gruppe anlegen

Die eingebaute Gruppen-Hilfe von Home Assistant kann keine Klima-Entitäten gruppieren. Die
Integration [Climate Group Helper](https://github.com/bjrnptrsn/climate_group_helper) kann es.
Du installierst sie über den Marketplace oder HACS.

1. Installiere **Climate Group Helper** und starte Home Assistant neu.
2. Gehe zu **Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen → Klimagruppen-Helfer**.
3. **Gruppenname:** zum Beispiel *Wohnzimmer*. **Klimageräte:** die Klima-Entitäten von
   FRITZ!SmartHome beider Regler.
4. Optional: Öffne **Einstellungen → Geräte & Dienste → Climate Group Helper**, wähle bei der neuen
   Gruppe **Konfigurieren** und stelle ein:

   | Einstellung | Wert | Warum |
   |---|---|---|
   | **Erweiterte Funktionen** | an | Zeigt die Einstellungen darunter. |
   | **Zieltemperatur Präzision** | *Halbes Grad (0.5°)* | Die Fritzbox nimmt nur Schritte von 0,5 °C an. |
   | **Sync-Modus** | *Mirror* | Dreht jemand an einem Regler, folgt der andere. |
   | **Sync-Attribute** | *HVAC-Modus* und *Temperatur (Ziel)* | Nur Betriebsart und Solltemperatur werden übertragen. |

   *Mirror* ist optional. Mit *Deaktiviert* gibt die Gruppe nur Änderungen weiter, die du über die
   Gruppe machst. **Mitgliederliste bereitstellen** brauchst du nicht, die Regler-Karte liest die
   Mitglieder auch ohne.

Die Gruppe bekommt eine Klima-Entität, zum Beispiel `climate.wohnzimmer`.

### Regler-Karte für die Gruppe

```yaml
type: custom:fritz-thermostat-dial
entity: climate.wohnzimmer
```

Die Karte liest die Mitglieder der Gruppe (Attribut `entity_id` oder `member_entities`) und
findet den Sensor Zeitplan jedes Mitglieds, wie [oben](#wie-die-karte-den-wochenplan-findet)
beschrieben. Der Regler steuert die Gruppe. Das Kalender-Symbol öffnet einen Plan für alle
Mitglieder:

![Dialog einer Gruppe: ein Plan für beide Regler](../assets/guide/dial-group.de.png)

- Die Überschrift ist der `name` der Karte oder der Name der Gruppe. Darunter nennt der Dialog
  die Regler, für die er gilt.
- **Speichern** schreibt den Plan mit einem Aufruf auf alle Mitglieder.
- **Komfort-**, **Eco-** und **Urlaubstemperatur** und **Zeitplan aktiv** gehen an alle
  Mitglieder.
- **Urlaub** und **Abwesenheit** gelten für alle Mitglieder. **Entfernen** löscht den Zeitraum
  bei jedem Mitglied, das einen Zeitraum mit demselben Beginn hat.
- Es gibt keine Raumauswahl und kein *Auch speichern für*: Der Dialog bearbeitet die Gruppe wie
  einen Raum.

Auf dem Handy füllt der Dialog den Bildschirm:

<img src="../assets/guide/dial-phone.de.png" alt="Dialog einer Gruppe auf dem Handy im dunklen Theme" width="320">

### Wenn die Regler unterschiedlich eingestellt sind

Der Dialog zeigt die Werte des ersten Mitglieds. Unterscheiden sich die Mitglieder in Plan,
Zeitplan-Schalter, Komfort-, Eco- oder Urlaubstemperatur, nennt ein Hinweis den Unterschied:

![Hinweis: Die Regler haben eine unterschiedliche Komfort-Temperatur](../assets/guide/card-linked.de.png)

Urlaube zeigt der Dialog für alle Mitglieder gemeinsam. Ein Zeitraum, den nicht alle haben, nennt die
Mitglieder, die ihn haben.

Jede Änderung im Dialog gilt für alle Mitglieder. Um sie anzugleichen, speichere den Plan einmal
oder gib die Temperatur noch einmal ein.

Halte die Pläne der Mitglieder gleich. Jeder Regler schaltet nach seinem eigenen Plan. Mit
unterschiedlichen Plänen schalten sie zu verschiedenen Zeiten, und mit *Mirror* würde die Gruppe
den Wechsel des einen Reglers auf den anderen übertragen.

### Sensoren Zeitplan selbst wählen

Findet die Karte den Sensor eines Mitglieds nicht, ist das Symbol gesperrt, und die Karte zeigt
*Nicht für jeden Regler der Gruppe einen Wochenplan gefunden*. Gib dann alle Sensoren als Liste an:

```yaml
type: custom:fritz-thermostat-dial
entity: climate.wohnzimmer
schedule_entity:
  - sensor.wohnzimmer_links_zeitplan
  - sensor.wohnzimmer_rechts_zeitplan
```

Im visuellen Editor kannst du dafür mehrere **Sensoren Zeitplan** wählen.

### Verknüpfte Thermostat-Karte (ohne FRITZ!SmartHome)

Ohne FRITZ!SmartHome kann die Thermostat-Karte mehrere Räume wie einen behandeln:

```yaml
type: custom:fritz-thermostat-card
title: Wohnzimmer
linked: true
entities:
  - sensor.wohnzimmer_links_zeitplan
  - sensor.wohnzimmer_rechts_zeitplan
```

Die Karte arbeitet dann wie der Dialog einer Gruppe oben: ein Plan, alle Änderungen gehen an
alle Regler, und ein Hinweis erscheint, wenn sie sich unterscheiden. Mit `linked: true` und nur
einem Raum verhält sich die Karte wie gewohnt.

Urlaub in verknüpften Räumen:

- Chip und Liste zeigen die Urlaube **aller** Räume. Ein Zeitraum, den nicht alle haben, nennt seine
  Räume (*nur …*). Bei verschiedenen Enden zeigt der Chip das späteste.
- **Entfernen** trifft nur Räume mit genau diesem Beginn und Ende.
- Ist ein Raum im Urlaub, gilt **Jetzt abwesend bis …** nur für die übrigen, damit der laufende
  Urlaub sein Ende behält. Zum Verlängern die Abwesenheit beenden und neu starten.
- Ein nicht lesbarer Raum wird als *Nicht verfügbar* genannt; die Karte behauptet dann nicht, es
  gebe keinen Urlaub.
- Die Urlaubstemperatur ist Pflicht, solange einer der Räume keine hat.

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| Das Kalender-Symbol ist gesperrt: *Kein Wochenplan gefunden* | Die Karte konnte dem Regler keinen Sensor Zeitplan zuordnen oder hat mehrere gefunden. Setze `schedule_entity`. Prüfe, ob der Regler ein Gerät dieser Integration ist. |
| Das Symbol einer Gruppe ist gesperrt | Mindestens einem Mitglied fehlt der Sensor Zeitplan, oder ein Mitglied ist keine Klima-Entität von FRITZ!SmartHome. Prüfe die Mitglieder der Gruppe oder setze `schedule_entity` als Liste. |
| *„…“ ist kein Sensor Zeitplan dieser Integration.* unter der Karte | Ein Eintrag in `schedule_entity` stimmt nicht. Nimm den Sensor **Zeitplan** (`sensor.…_zeitplan`, englisch `sensor.…_schedule`). |
| Die Karte sagt, sie braucht FRITZ!SmartHome | Die Regler-Karte funktioniert nur mit Klima-Entitäten von FRITZ!SmartHome. Richte FRITZ!SmartHome ein oder nimm `custom:fritz-thermostat-card`. |
| *Custom element doesn't exist: fritz-thermostat-dial* | Starte Home Assistant nach der Installation oder einem Update der Integration neu. |
| Nach einem Update zeigt die Handy-App noch die alte Karte | Leere den Frontend-Cache der Companion App (**Einstellungen → Companion App → Fehlerbehebung → Frontend-Cache zurücksetzen**, auf iOS unter **Debugging**) oder beende die App ganz. Im Browser lade die Seite mit Strg+Umschalt+R neu. |
| Der Reiter Urlaub meldet *Nicht verfügbar* | Das Thermostat war länger als 25 Minuten nicht lesbar. Verbindung von Fritzbox und Thermostat prüfen. |
| *Speichern* scheitert mit *not available (…)* | Eines der Thermostate der Karte meldet die Fritzbox nicht mehr. Die anderen wurden gespeichert. |
| *Speichern* scheitert mit *Die FRITZ!Box hat Benutzername oder Passwort abgelehnt* | In der Integration neu anmelden. |
| *Speichern* scheitert mit *Zugriff verweigert … benötigt das Recht 'FRITZ!Box Einstellungen'* | Gib dem Fritzbox-Benutzer dieser Integration das Recht **FRITZ!Box Einstellungen**. |
| Die Fritzbox zeigt einen anderen Plan als Home Assistant | Der Regler steckt vermutlich noch in einer Gruppe der Fritzbox. Lösche die Gruppe in der Fritzbox ([warum](#gruppen-der-fritzbox)). |
| Ein Regler steht zweimal unter Geräte | So gewollt: ein Gerät je Integration, siehe [oben](#jeder-regler-erscheint-zweimal). |
