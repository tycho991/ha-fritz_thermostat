# Design

## Context

Motivation und Umfang: siehe proposal.md. Anforderungen: siehe `specs/thermostat-dial-card/spec.md`.

**Was es schon gibt (0.4.0):**
- `frontend.py` stellt `frontend/` unter `/fritzbox_thermostat_presets/frontend` bereit (`cache_headers=False`) und lädt `fritz-thermostat-card.js?v=<version>` per `add_extra_js_url` in jede Seite.
- `fritz-thermostat-card` nimmt `entities: [<Sensor Zeitplan>]`.
  - Bei genau einem Raum zeigt sie dessen Namen als Überschrift statt der Raumauswahl.
  - Ihre Entwürfe hält sie in `this._drafts` je Raum, solange das Element lebt.
  - Rahmen und Hintergrund zeichnet sie mit `--ha-card-background`, `--ha-card-border-width`, `--ha-card-border-radius` und `--ha-card-box-shadow`.
- Die Elemente werden erst definiert, wenn `home-assistant` definiert ist (Polyfill für Scoped Registries ab 2026.10).

**Geprüft im Image `home-assistant:2026.10.2`:**
- **AVM-Integration `fritzbox`:**
  - `FritzBoxEntity` setzt für Entitäten ohne Beschreibung, darunter `climate`, `_attr_unique_id = ain`.
  - `ain` ist bei pyfritzhome das XML-Attribut `identifier`, beim 301 in der Form `"12345 0000001"`.
  - Das Gerät hat die Kennung `("fritzbox", device_and_unit_id[0])`.
- **Unsere Integration:** Sie verwendet dieselbe Form als UID. Der Sensor *Zeitplan* hat die `unique_id` `"<UID>_schedule"`, auf gravitino etwa `"12345 0000001_schedule"`.
- **Websocket `config/entity_registry/get`:** Er ist **nicht** mit `require_admin` versehen und liefert `unique_id` und `platform` für eine Entität. `hass.entities` (Anzeige-Register) enthält keine `unique_id`.
- **Thermostat-Karte des Frontends:**
  - Sie rendert `hui-card-features` und hat oben rechts das Symbol ⋮ (`.more-info`, `position:absolute; inset-inline-end:0`).
  - Der Titel ist zentriert mit `padding: 8px 30px`.
- `window.customCardFeatures` gibt es, aber die Feature-Zeile wurde verworfen (siehe proposal.md).

**gravitino:** Seit dem 30.11.2026 läuft dort die AVM-Integration *FRITZ!SmartHome* (Eintrag Version 1.2, Host als URL), neben *FRITZ!Box Tools* (`fritz`). Sie hat je 301-Regler eine Klima-Entität `climate.fritz_dect_301_<raum>`.
- **Bestätigt:** Die `unique_id` der Klima-Entität ist genau die UID unseres Thermostats, in derselben Schreibweise mit Leerzeichen (Form `12345 0000001`). Die Zuordnung über die AIN trifft also ohne Umweg über den Namen. In ha-dev zeigt die AVM-Integration (eingerichtet über den Config Flow) dasselbe.
- **Entitäts-IDs:** Sie kollidieren nicht. Die AVM-Integration nutzt z. B. `sensor.<raum>_komfort_temperatur`, wir `number.<raum>_komfort_temperatur`.

**ha-dev:** Auch dort fehlt die AVM-Integration.
1. Zuerst wird damit der Hinweis ohne AVM-Integration geprüft.
2. Danach wird sie für den Test eingerichtet. Sie liest die Box nur. Geschrieben wird erst, wenn jemand am Regler dreht.

## Goals / Non-Goals

**Goals:**
- Die Thermostat-Karte bleibt das Original des Frontends: Updates von Home Assistant ändern ihr Aussehen mit, ohne dass diese Karte nachzieht.
- Kein Code von `fritz-thermostat-card` wird kopiert. Der Dialog verwendet das Element selbst.
- Die Zuordnung ist reine Logik in `model.js` und mit Node testbar.
- Die Integration bleibt ohne AVM-Integration voll nutzbar. Die neue Karte ist eine Ergänzung für Installationen mit AVM-Integration.

**Non-Goals:**
- Keine eigene Klima-Entität und kein selbst gezeichneter Regler.
- Kein eigener Dialog-Stapel von Home Assistant (`ha-dialog`, `more-info`), weil beide intern sind.
- Keine Python-Änderung außer dem Laden des zweiten Moduls. Die AIN bekommt die Karte aus dem Register, nicht aus einem neuen Attribut.

## Decisions

### 1. Eigenes Modul `fritz-thermostat-dial.js`, von `frontend.py` geladen

`frontend.py` lädt beide Einstiegsmodule mit `?v=<version>`, aus einer Liste `CARD_FILES`. Beide importieren `model.js` mit derselben Angabe: `await import(new URL(\`./model.js${new URL(import.meta.url).search}\`, import.meta.url).href)`. Ein statisches `import "./model.js"` hätte keine Versionsangabe. Dann könnte die App nach einem Update eine alte `model.js` aus dem Cache mit einer neuen Karte kombinieren. Aufgefallen ist das beim Test der Gruppen auf gravitino, wo sich nur `model.js` geändert hatte. Weil beide Karten dieselbe Adresse nutzen, teilen sie sich eine Instanz.

Für den Dialog wartet es auf `customElements.whenDefined("fritz-thermostat-card")` und erzeugt das Element per `document.createElement`. Ein direkter Import von `./fritz-thermostat-card.js` würde ohne `?v=` eine zweite Modul-Instanz unter anderer URL laden. Ihr `define` würde zwar übersprungen, aber den Code doppelt ausführen.

Die Elemente `fritz-thermostat-dial` und `fritz-thermostat-dial-editor` werden wie bisher erst definiert, wenn `home-assistant` definiert ist.

*Alternative:* beide Karten in einer Datei. Verworfen, weil die Datei schon 1.450 Zeilen hat und die neue Karte unabhängig ist.

### 2. Eingebaute Thermostat-Karte über `loadCardHelpers`

- **Erzeugen:** `const helpers = await window.loadCardHelpers(); this._card = helpers.createCardElement({ type: "thermostat", ...passthrough })`. In `passthrough` stehen alle Schlüssel der Konfiguration außer `type` und `schedule_entity`, darunter `entity`, `name`, `features` und `show_current_as_primary`.
- **Weitergeben:** `hass` reicht die Karte bei jedem Setzen weiter, `layout` und `preview` (Raster-Ansicht, Editor-Vorschau) ebenfalls, wenn Lovelace sie setzt.
- **Größe:** `getCardSize()` und `getGridOptions()` fragen die innere Karte. Solange sie noch nicht da ist, gelten Werte wie die der Thermostat-Karte, etwa `{ columns: 12, rows: "auto", min_columns: 6 }`.
- **Neu erzeugen:** Ändert sich die Konfiguration, wird die innere Karte nur dann neu erzeugt, wenn sich `passthrough` geändert hat. Ein anderer `schedule_entity` ändert nur die Zuordnung.
- **Ohne Klima-Entität:**
  - Steht `entity` nicht in `hass.states` oder ist leer, zeigt die Karte statt der inneren Karte einen Hinweis im eigenen Rahmen. Den Rahmen zeichnet sie mit denselben Variablen `--ha-card-*` wie `fritz-thermostat-card`.
  - Der Hinweis nennt die fehlende Entität, falls eine konfiguriert ist, die AVM-Integration *FRITZ!SmartHome* und `custom:fritz-thermostat-card`.
  - Taucht die Entität auf, etwa nach Einrichten der AVM-Integration, erscheint die Thermostat-Karte ohne Neuladen.
- **Ohne `loadCardHelpers`:** Fehlt die Funktion, etwa nach einer künftigen Umstellung, zeigt die Karte einen Hinweis statt einer leeren Fläche.

*Alternative:* `document.createElement("hui-thermostat-card")` direkt. Das hängt noch stärker an internen Namen und lädt das Element nicht nach. `loadCardHelpers` ist der Weg, den eigene Karten seit Jahren nutzen.

### 3. Symbol als Überlagerung oben links

Das Element `fritz-thermostat-dial` hat einen Shadow Root mit `:host { display:block; position:relative }`. Darin liegen die innere Karte und ein `<button class="schedule">` mit `position:absolute; top:0; inset-inline-start:0; z-index:1`.

**Maße:**
- Das Symbol ist 40×40 Pixel groß, zeigt einen SVG-Kalender (mdi `calendar-clock`) mit 20 Pixel und hat die Farbe `--secondary-text-color`.
- Es sitzt spiegelbildlich zum Symbol ⋮. Der Titel der Thermostat-Karte hat links 30 Pixel Polsterung. Bei sehr langen Namen schneidet der Titel 10 Pixel früher ab, das ist hingenommen.

**Zustände:**
- **Gesperrt** (kein Sensor): `disabled`, gedämpfte Deckkraft. `title` und `aria-label` nennen `schedule_entity`.
- **Ungespeicherte Änderungen:** ein Punkt in `--primary-color` an der Ecke des Symbols, im Text „ungespeicherte Änderungen“ ergänzt.

*Alternative:* oben rechts neben ⋮. Verworfen, weil das Symbol dort in den Titel ragt und zwei gleich aussehende Symbole nebeneinander stehen.

### 4. Zuordnung in `model.js`, Daten aus dem Register

Reine Funktionen in `model.js`:
- `ainKey(value)` entfernt alle Leerzeichen und eine Endung `-1`. Beim 301 hat die Einheit eine eigene UID mit `-1` (siehe `tests/fixtures/thermostat_config.json`), auf gravitino steht die UID ohne Endung. Verglichen wird damit immer die AIN des Geräts. Ein Heizkörperregler hat nur eine Einheit, eine Verwechslung ist deshalb ausgeschlossen.
- `scheduleUid(uniqueId)` liefert den Teil vor `_schedule`.
- `nameKey(name)` gibt den Namen ohne Leerzeichen am Rand und in Kleinbuchstaben zurück.
- `matchSchedule({ explicit, climate, candidates })` gibt `{ entity, reason }` zurück, mit `reason` aus `explicit`, `ain`, `name`, `ambiguous`, `invalid` oder `none`.
  - `climate` ist `{ uniqueId, platform, deviceName }`.
  - `candidates` ist `[{ entityId, uniqueId, deviceName }]` aller Sensoren *Zeitplan* dieser Integration.

Die Karte sammelt die Daten so:
- Kandidaten sind Einträge in `hass.entities` mit `platform === "fritzbox_thermostat_presets"` und `translation_key === "schedule"`. Der Gerätename kommt aus `hass.devices[device_id]` (`name_by_user || name`).
- Die `unique_id` der Klima-Entität und der Kandidaten kommt einmal per `config/entity_registry/get`. Die Ergebnisse bleiben in einem Cache auf Modulebene, der Schlüssel ist `entity_id`. Neu angefragt wird nur, wenn neue Entitäten auftauchen.
- Die AIN wird nur genommen, wenn die Klima-Entität die Plattform `fritzbox` hat.
- Schlägt der Websocket-Aufruf fehl, etwa bei alten Versionen oder fehlenden Rechten, entfällt die AIN, und die Zuordnung über den Namen greift.

*Alternative:* ein neues Attribut `ain` am Sensor *Zeitplan*. Verworfen, weil es eine Python-Änderung und ein Attribut nur für die Karte wäre. Die `unique_id` trägt die AIN schon.

*Alternative:* die Geräte beider Integrationen zusammenführen, über eine gemeinsame Gerätekennung `("fritzbox", ain)`. Verworfen, weil das die Geräte bestehender Installationen umbaut. Siehe proposal.md.

### 5. Dialog mit `<dialog>` und `showModal()`

- **Aufbau:** Der Dialog ist ein natives `<dialog>` im Shadow Root der Karte. `showModal()` legt ihn in die Top Layer des Browsers. Er liegt damit über dem ganzen Dashboard, unabhängig von `transform` oder `overflow` der Vorfahren, hält den Fokus und schließt mit Escape.
- **Schließen:** Ein Klick auf `::backdrop` kommt als Klick auf das `<dialog>`-Element selbst an und schließt ihn. Klicks auf den Inhalt landen auf inneren Elementen.
- **Fokus:** Beim Schließen setzt die Karte den Fokus auf das Symbol.
- **Kopfzeile:** Titel „Wochenplan“ / „Weekly schedule“ und eine Schaltfläche ✕.
- **Fläche:** Der Hintergrund ist `--card-background-color`, der Rand rund mit `--ha-card-border-radius`. Breite `min(720px, 100vw - 32px)`, Höhe höchstens `100vh - 32px` mit eigenem Scrollen.
- **Handy:** Unter 600 Pixel Breite ist der Dialog per Media Query 100 % breit und hoch, ohne Rundung.
- **Eingebettete Karte:** Der Dialog setzt an `fritz-thermostat-card` die Variablen `--ha-card-border-width: 0`, `--ha-card-box-shadow: none` und `--ha-card-background: transparent`. So sitzt sie ohne zweiten Rahmen in der Dialogfläche, ohne Änderung an der Karte.

**Lebensdauer:**
- Das Element `fritz-thermostat-card` wird beim ersten Öffnen erzeugt und bleibt danach im geschlossenen `<dialog>`. So bleiben `_drafts` erhalten (Anforderung „Ungespeicherte Änderungen im Dialog“).
- Ändert sich der zugeordnete Sensor, wird es neu erzeugt.
- `hass` bekommt es nur, solange der Dialog offen ist, und einmal beim Öffnen. Geschlossen zeichnet es nicht bei jeder Zustandsänderung neu. Den Hinweis „Plan wurde außerhalb geändert“ prüft es beim Öffnen mit dem aktuellen `hass`.

**Markierung:**
- `fritz-thermostat-card` bekommt einen öffentlichen, nur lesbaren Getter `hasUnsavedChanges` (`this._drafts.size > 0`). Das ist die einzige Änderung an der bestehenden Karte, ihr Verhalten bleibt gleich.
- Die Dial-Karte liest den Getter beim Schließen und setzt danach die Markierung am Symbol.

*Alternative:* eigene Überlagerung mit `position:fixed`. Verworfen, weil `fixed` unter Vorfahren mit `transform` (Sections-Ansicht, Animationen) relativ zum Vorfahren liegt und Fokus und Escape selbst gebaut werden müssten.

*Alternative:* die Detailansicht von Home Assistant per Event `hass-more-info`. Verworfen, weil sich ihr Inhalt nicht durch eine eigene Karte ersetzen lässt.

### 6. Editor

`ha-form` mit diesem Schema:
- `entity` (Pflicht): Selektor `entity` mit `filter: { domain: "climate", integration: "fritzbox" }`.
- `schedule_entity`: Selektor `entity` mit `filter: { domain: "sensor", integration: "fritzbox_thermostat_presets" }`.
- `name`: Selektor `text`.

Beschriftungen kommen aus `computeLabel` mit den Texten der Karte (de/en). Leere Werte entfernt der Editor vor `config-changed`.

Ohne `ha-form` fällt er auf zwei `<select>` und ein Textfeld zurück, wie beim Editor der bestehenden Karte (Option `_forceFallback` für den Test).

`getStubConfig(hass)` nimmt die erste Klima-Entität mit `platform === "fritzbox"`, die in `hass.states` steht. Gibt es keine, liefert es `{ entity: "" }`. Die Vorschau zeigt dann den Hinweis ohne AVM-Integration (Entscheidung 2).

### 7. Tests und Prüfung

- **Node** (`tests/frontend/model.test.mjs`): `ainKey`, `nameKey` und `matchSchedule` mit allen `reason`-Werten. Dazu Leerzeichen in der AIN und eine Endung `-1`, ein Gerät mit `name_by_user`, eine Klima-Entität einer anderen Plattform mit passender `unique_id` (wird nicht über die AIN zugeordnet) und zwei gleich benannte Geräte.
- **Python** (`tests/test_frontend.py`): beide Module werden mit Version geladen, und das zweite Modul liegt im ausgelieferten Ordner.
- **ha-dev mit Playwright, zuerst ohne AVM-Integration:** Kartenauswahl und Vorschau zeigen den Hinweis mit Verweis auf *FRITZ!SmartHome* und `custom:fritz-thermostat-card`, ebenso eine Karte mit `entity: climate.gibt_es_nicht`.
- **Danach mit AVM-Integration:**
  - Die AVM-Integration wird eingerichtet, mit denselben Zugangsdaten wie unsere Integration, die nur in den Speicher gelesen werden.
  - Geprüft wird das Format der `unique_id` der echten Klima-Entität im Vergleich zu unserem Sensor. Das ist die Annahme aus dem Context.
  - Dann Karte, Symbol, Dialog, Escape, ✕, Klick auf den Hintergrund, Fokus, Entwurf behalten, gesperrtes Symbol, Editor, helles und dunkles Theme, 1280 und 360 Pixel.
- **Echttest:** Nur das Speichern eines Plans aus dem Dialog schreibt auf die Box. Das läuft mit Freigabe für ein genanntes Thermostat, wie beim Test der Karte, und mit Sicherung und Rückspielen.

### 8. Gruppen und verknüpfte Räume (ergänzt am 30.11.2026)

**Anlass:** In einem Zimmer auf gravitino hängen zwei Regler. Der Nutzer hat sie mit *Climate Group Helper* (bjrnptrsn/climate_group_helper 1.21.0) zu einer Gruppe zusammengefasst, mit Spiegelung von Solltemperatur und HVAC-Modus. Die Gruppe trägt ihre Mitglieder immer im Attribut `member_entities`. Im Attribut `entity_id`, wie die Gruppen von Home Assistant selbst, stehen sie nur mit der Option `expose_member_entities`, die standardmäßig aus ist (`status.py`). Das zeigte erst der Test des Nutzers auf gravitino: Das Symbol war gesperrt, weil die Karte zuerst nur `entity_id` las.

**Erkennen:** `groupMembers(attributes, own)` in `model.js` gibt die Klima-Entitäten aus `entity_id` zurück, sonst aus `member_entities`, ohne die Gruppe selbst. Eine Liste nur aus anderen Domänen zählt nicht als Gruppe.

**Zuordnen:** `matchSchedules({ explicit, climates, candidates })` in `model.js` ruft für jedes Mitglied `matchSchedule` auf und gibt `{ entities, reason }` zurück, mit `reason` zusätzlich `group`. Eine Gruppe bekommt nur dann Sensoren, wenn jedes Mitglied genau einen hat. Würde nur ein Teil gespeichert, liefen die Pläne auseinander, und die Spiegelung der Gruppe würde zu den Schaltzeiten hin und her schreiben. `schedule_entity` darf eine Liste sein; der erste ungültige Eintrag kommt als `invalid` zurück und erscheint im Hinweis. Die `unique_id` fragt die Karte nur für Mitglieder der Plattform `fritzbox` ab.

**Dialog:** Bei mehreren Sensoren bekommt `fritz-thermostat-card` die Konfiguration `{ entities, linked: true, title }`. `title` ist `name` der Karte oder sonst `friendly_name` der Gruppe. Das Element wird neu erzeugt, wenn sich diese Konfiguration ändert.

**`linked` in `fritz-thermostat-card`:** Die Option gilt nur bei mehr als einem Raum.
- Die Karte zeigt den ersten Raum, ohne Raumauswahl, und darunter „Gilt für …“.
- Speichern schreibt an alle Räume.
- Temperaturfelder tragen statt der Entität ihre Rolle (`data-role`). Die Ziele kommen aus `_targets(role)`, bei `linked` aus allen Räumen, sonst nur aus dem gezeigten.
- Der Zeitplan-Chip nutzt bei `linked` `turn_on` bzw. `turn_off` statt `toggle`, damit unterschiedliche Räume danach gleich stehen.
- Urlaub und Abwesenheit gelten immer für alle Räume. *Entfernen* geht nur an Räume, die einen Zeitraum mit demselben Beginn haben, weil `clear_holidays` mit `start` sonst einen Fehler wirft.
- `_linkedDifferences()` vergleicht Plan, Schalter, Komfort und Eco mit dem ersten Raum, und der Hinweis nennt die Unterschiede. Die Karte zeichnet bei `linked` auch dann neu, wenn sich ein anderer Raum ändert.

**Editor:** Die Auswahl der Klima-Entität nutzt `filter: { domain: "climate" }` mit `include_entities` aus den Klima-Entitäten der AVM-Integration und den Gruppen, die mindestens eine davon enthalten. Ein Filter auf die Integration allein würde Gruppen ausschließen. `schedule_entity` ist ein Mehrfach-Selektor; ein Eintrag bleibt in der Konfiguration eine Entitäts-ID, mehrere werden eine Liste. Der Rückfall ohne `ha-form` nutzt ein `<select multiple>`.

*Alternative:* Fritzbox-Gruppen in dieser Integration als Gerät mit Klima-Entität unterstützen. Verworfen vom Nutzer. Das hätte die Entscheidung aus `hide-fritzbox-groups` und das Non-Goal „keine eigene Klima-Entität“ aufgehoben.

*Alternative:* Pläne einzeln mit Raumauswahl im Dialog. Verworfen, weil dann ungleiche Pläne entstehen, die die Spiegelung der Gruppe stören.

## Risks / Trade-offs

- **[`loadCardHelpers` ist nicht offiziell dokumentiert]** → Die Karte zeigt einen Hinweis, wenn die Funktion fehlt. Die Mindestversion 2025.3 hat sie, 2026.10 auch, beides wird in ha-dev geprüft.
- **[Die AIN der AVM-Integration hat ein anderes Format als angenommen]** → Normalisierung ohne Leerzeichen und `-1`, und die Zuordnung über den Namen greift. Der Test in ha-dev prüft das echte Format.
- **[Zwei Integrationen fragen dieselbe Box ab]** → Bewusst so entschieden (proposal.md), nur wer die Regler-Karte will, braucht beide. Die Last ist gering: Die AVM-Integration nutzt die AHA-Schnittstelle alle 30 Sekunden, unsere die REST-API.
- **[Die Karte erscheint in der Kartenauswahl auch ohne AVM-Integration]** → Die Einträge in `window.customCards` sind statisch. Die Vorschau zeigt dann gleich den Hinweis mit dem Weg über `custom:fritz-thermostat-card`.
- **[Der Titel der Thermostat-Karte wird bei langen Namen 10 Pixel früher abgeschnitten]** → hingenommen. Wer will, setzt `name`.
- **[Die Dialog-Karte bekommt geschlossen kein `hass`]** → Beim Öffnen bekommt sie den aktuellen Stand und prüft dann, ob der Plan inzwischen außerhalb geändert wurde. Verloren geht nichts.
- **[Gruppen-Integrationen ohne Attribut `entity_id` oder `member_entities`]** → Die Karte behandelt die Entität dann wie einen einzelnen Regler. Das Symbol ist gesperrt, und `schedule_entity` mit einer Liste hilft.
- **[Mitglieder mit unterschiedlichen Plänen bei `linked`]** → Ein Hinweis nennt die Unterschiede. Speichern gleicht den Plan an, Temperaturen gleicht eine Änderung des Felds an.
- **[Ein Klick auf `::backdrop` ist auf Touch-Geräten schwer von einem Klick auf den Rand zu unterscheiden]** → Der Inhalt füllt den Dialog ohne eigenen Rand. Klicks im Dialog treffen immer ein inneres Element.

## Migration Plan

- **Upgrade:** Nichts zu tun. Die neue Karte steht nach dem Update zur Verfügung, bestehende Dashboards bleiben unverändert.
- **gravitino:** 0.5.0 über den Marketplace aktualisieren. Für die Regler-Karte zusätzlich die AVM-Integration *FRITZ!SmartHome* einrichten, mit einem Fritzbox-Benutzer mit Smart-Home-Recht. Ohne sie bleibt `fritz-thermostat-card`.
- **Rollback:** Version 0.4.0 im Marketplace wählen. Karten vom Typ `custom:fritz-thermostat-dial` zeigen dann den Fehler „Custom element doesn't exist“, bis sie entfernt werden.

## Open Questions

- Zeigt die Thermostat-Karte bei einer Klima-Entität der AVM-Integration im Modus „Aus“ (Box: `off`) oder während eines Urlaubs etwas, das mit unserem Symbol kollidiert? Das klärt der Test in ha-dev. Höchstens die Lage des Symbols würde sich ändern.
  - **Geklärt am 30.11.2026 (Aufgabe 5.1):** Im Modus „Aus“, nur im Browser vorgegeben, zeigt die Karte „Aus“ in der Mitte, und das Symbol bleibt frei und bedienbar. Den Fall Urlaub hat der Test nicht abgedeckt, kein Regler war im Urlaub.
