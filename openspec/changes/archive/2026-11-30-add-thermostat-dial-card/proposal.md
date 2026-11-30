# Proposal

## Why

Die Karte `custom:fritz-thermostat-card` aus 0.4.0 ist ein Werkzeug zum Bearbeiten: Wochenraster, Temperaturfelder und Urlaub brauchen Platz, und für den Alltag ist sie zu groß. Wer die AVM-Integration *FRITZ!SmartHome* nutzt, sieht im Alltag lieber die runde Thermostat-Karte von Home Assistant mit Ist- und Solltemperatur und will nur bei Bedarf in den Wochenplan wechseln. Diese Verbindung fehlt bisher: Die Thermostat-Karte kennt den Wochenplan der Fritzbox nicht, und unsere Karte hat keinen Drehregler.

## What Changes

- **Neue Karte `custom:fritz-thermostat-dial`** für Installationen mit der AVM-Integration *FRITZ!SmartHome*:
  - Sie zeigt die eingebaute Thermostat-Karte von Home Assistant (`type: thermostat`) für eine Klima-Entität der AVM-Integration (`climate.*`, Plattform `fritzbox`), unverändert in Aussehen und Bedienung.
  - Oben links liegt ein kleines Kalender-Symbol über der Karte. Ein Tipp darauf öffnet einen Dialog mit der bestehenden `fritz-thermostat-card` für genau dieses Thermostat: Wochenraster, Temperaturen und Urlaub.
  - Oben rechts liegt in der Thermostat-Karte schon das Symbol ⋮ für die Detailansicht von Home Assistant.
- **Ohne AVM-Integration** gibt es keine Regler-Karte. Die Integration bleibt mit der bestehenden `fritz-thermostat-card` voll nutzbar. Die neue Karte zeigt dann statt des Reglers einen Hinweis auf die AVM-Integration und auf die bestehende Karte.
- **Zuordnung Klima-Entität → Sensor *Zeitplan*:**
  1. Ist `schedule_entity` gesetzt, gilt dieser Sensor.
  2. Sonst über die AIN: Die AVM-Integration verwendet die AIN als `unique_id` der Klima-Entität, unsere Sensoren verwenden `<AIN>_schedule`.
  3. Sonst über den gleichen Gerätenamen.

  Findet die Karte keinen Sensor, zeigt sie die Thermostat-Karte trotzdem. Das Symbol ist dann ausgegraut und erklärt, dass `schedule_entity` gesetzt werden muss.
- **Weitere Einstellungen:**
  - Die Schlüssel `name`, `show_current_as_primary`, `features` und alle weiteren außer `entity` und `schedule_entity` gibt die Karte unverändert an die Thermostat-Karte weiter.
  - Der visuelle Editor bietet Klima-Entität (AVM-Integration), Sensor *Zeitplan* (optional) und Name.
- **Dialog:**
  - Er öffnet sich auch auf dem Handy, dort im Vollbild. Er schließt über ✕, die Escape-Taste oder einen Tipp neben den Dialog.
  - Ungespeicherte Änderungen am Wochenplan bleiben beim Schließen erhalten und erscheinen beim nächsten Öffnen wieder.
- **Gruppen (ergänzt am 30.11.2026):** Zwei Regler in einem Zimmer regelt man in Home Assistant mit einer Klima-Gruppe, etwa aus *Climate Group Helper*. Home Assistant selbst hat keine Klima-Gruppen, und Fritzbox-Gruppen kommen weder über die AVM-Integration noch über diese Integration an.
  - `entity` darf eine solche Gruppe sein. Die Karte liest die Mitglieder aus dem Attribut `entity_id` oder `member_entities` und ordnet jedem seinen Sensor *Zeitplan* zu. `schedule_entity` nimmt auch eine Liste.
  - Der Dialog zeigt dann einen Plan für alle Mitglieder. Dafür bekommt `fritz-thermostat-card` die Option `linked: true` (mit `title`): Plan, Temperaturen, Zeitplan-Schalter, Urlaub und Abwesenheit gelten für alle Räume der Karte, und ein Hinweis zeigt, worin sie sich unterscheiden.
- Die Karte wird wie die bestehende mit der Integration ausgeliefert und erscheint in der Kartenauswahl.
- README (de/en), CHANGELOG, Version 0.5.0.

Bewusst **nicht** in diesem Change:
- **Keine eigene Klima-Entität und kein eigener Regler.** Ohne AVM-Integration gibt es keine Regler-Karte, dafür bleibt `fritz-thermostat-card`. Die Integration hängt weiter nicht von der AVM-Integration ab.
- **Keine Änderung an `fritz-thermostat-card`** außer dem, was sie für den Dialog braucht: den Getter `hasUnsavedChanges` und die Option `linked` für Gruppen. Ihre übrigen Anforderungen bleiben gleich.
- **Keine eigene Gruppen-Logik:** Die Karte bildet keine Gruppen und gleicht keine Regler ab. Das übernimmt die Gruppe selbst, etwa *Climate Group Helper* mit Spiegelung der Solltemperatur.
- **Kein Card-Feature** für die Kachel-Karte oder die eingebaute Thermostat-Karte. Die Feature-Zeile wurde zugunsten des Eck-Symbols verworfen.
- **Keine Zusammenführung der Geräte:** AVM-Integration und diese Integration haben weiter je ein Gerät pro Thermostat.

## Capabilities

### New Capabilities

- `thermostat-dial-card`: die Karte mit der eingebauten Thermostat-Karte und dem Symbol zum Wochenplan. Umfasst Auslieferung, Konfiguration und Editor, Zuordnung zur Klima-Entität, Symbol, Dialog und Hinweise bei fehlender AVM-Integration oder fehlenden Daten.

### Modified Capabilities

- `thermostat-card`: neue Anforderungen zu verknüpften Räumen (Konfiguration, Anzeige, Schreiben; `linked: true`, `title`), damit der Dialog einer Gruppe einen Plan für alle Mitglieder bearbeitet. Ohne `linked` bleibt die Karte, wie sie ist.

## Impact

- **Code:**
  - Neu: `frontend/fritz-thermostat-dial.js` mit der Karte, dem Dialog und dem Editor.
  - Erweitert:
    - `frontend/model.js` um die reine Zuordnungslogik (AIN normalisieren, Sensor finden).
    - `frontend.py` lädt das zweite Modul in jedes Dashboard.
    - `manifest.json`: Version 0.5.0.
- **Tests:**
  - Node-Tests für die Zuordnung.
  - Ein Python-Test, dass beide Module geladen werden.
  - Die Oberfläche wird in `ha-dev` mit Playwright geprüft. Dafür bekommt `ha-dev` die AVM-Integration *FRITZ!SmartHome*, die die Box nur liest. Vorher prüft Playwright den Hinweis ohne AVM-Integration.
- **Home Assistant:**
  - Die Thermostat-Karte entsteht über `window.loadCardHelpers().createCardElement(...)`. Das ist der übliche, aber nicht offiziell dokumentierte Weg für eigene Karten, die eingebaute Karten enthalten.
  - Die `unique_id` liest die Karte über den Websocket-Befehl `config/entity_registry/get`, der keine Adminrechte braucht.
  - Mindestversion bleibt 2025.3.
- **gravitino:** Für die Regler-Karte muss dort die AVM-Integration *FRITZ!SmartHome* eingerichtet werden. Bisher läuft dort nur *FRITZ!Box Tools* (`fritz`). Ohne sie bleibt es bei `fritz-thermostat-card`.
- **Fritzbox:** keine neuen Anfragen durch diese Integration. Die AVM-Integration fragt die Box über ihre eigene Schnittstelle ab.
