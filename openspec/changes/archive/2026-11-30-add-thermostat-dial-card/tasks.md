# Tasks

Grundlage ist `main` ab 0.4.0 (mit dem Upstream-Merge aus PR #7).

- **Python:** Neue Logik entsteht dort nicht, nur das Laden des zweiten Moduls.
- **Testgerät:** ein vom Nutzer am 30.11.2026 benannter Regler (UID endet auf 742).
- **Schreiben auf die echte Box:** nur in Aufgabe 5.3. Vorher bestätigt Claude die Freigabe für diesen Regler noch einmal kurz; eine frühere Freigabe gilt nicht. Die AIN und echte Namen werden in Notizen und Commits anonymisiert.
- **gravitino:** Schreibzugriffe dort nur mit Freigabe.

## 1. Zuordnung in `model.js` (Design-Entscheidung 4)

- [x] 1.1 Reine Funktionen `ainKey`, `scheduleUid`, `nameKey` und `matchSchedule({ explicit, climate, candidates })` → `{ entity, reason }` mit `reason` aus `explicit`, `ain`, `name`, `ambiguous`, `invalid` oder `none`. AIN nur bei Plattform `fritzbox`.
  - Prüfen: neue Fälle in `tests/frontend/model.test.mjs`, grün mit `node --test 'tests/frontend/*.test.mjs'`:
    - AIN mit und ohne Leerzeichen und mit Endung `-1`;
    - ausdrückliche Angabe schlägt AIN;
    - ungültige Angabe → `invalid` ohne Ersatz;
    - Name mit Leerzeichen am Rand und anderer Schreibweise;
    - `name_by_user` statt `name`;
    - zwei gleich benannte Geräte → `ambiguous`;
    - andere Plattform mit passender `unique_id` → keine Zuordnung über die AIN;
    - kein Treffer → `none`.

## 2. Auslieferung (Design-Entscheidung 1)

- [x] 2.1 `frontend.py` lädt beide Einstiegsmodule aus einer Liste `CARD_FILES` mit `?v=<version>`. Neues Grundgerüst `frontend/fritz-thermostat-dial.js`, das `fritz-thermostat-dial` und `fritz-thermostat-dial-editor` erst nach `home-assistant` definiert und sich in `window.customCards` einträgt („FRITZ!DECT Thermostat (Regler)“, de/en-Beschreibung mit Hinweis auf *FRITZ!SmartHome*).
  - Prüfen: `tests/test_frontend.py` belegt beide URLs mit der Version und dass beide Dateien im Ordner liegen.
  - `pytest`, ruff und hassfest sind grün.
  - In ha-dev liefert `GET /fritzbox_thermostat_presets/frontend/fritz-thermostat-dial.js` die Datei.

## 3. Karte (Design-Entscheidungen 2 und 3)

- [x] 3.1 Hinweis ohne AVM-Integration, im eigenen Rahmen. Er nennt die fehlende Entität, falls konfiguriert, *FRITZ!SmartHome* und `custom:fritz-thermostat-card`. `getStubConfig` liefert ohne AVM-Klima-Entität `{ entity: "" }`.
  - Prüfen: In ha-dev ohne AVM-Integration zeigen die Vorschau in der Kartenauswahl und eine Karte mit `entity: climate.gibt_es_nicht` den Hinweis. Weder eine Thermostat-Karte noch ein Symbol erscheinen (Screenshot hell und dunkel, de und en).
- [x] 3.2 ha-dev um die AVM-Integration *FRITZ!SmartHome* erweitern, über den Config Flow der lokalen REST-API, mit Host, Benutzer und Passwort aus dem Eintrag unserer Integration (nur im Speicher, nicht ausgegeben).
  - Prüfen: Klima-Entitäten erscheinen.
  - Für den Testregler sind die `unique_id` der Klima-Entität (per `config/entity_registry/get`) und die `unique_id` unseres Sensors *Zeitplan* gegenübergestellt. Auf gravitino ist das schon bestätigt (design.md, Context), ha-dev muss dasselbe zeigen.
  - Die Karte aus 3.1 wechselt ohne Neuladen vom Hinweis zur Thermostat-Karte, sobald die Entität existiert.
- [x] 3.3 Eingebettete Thermostat-Karte über `loadCardHelpers().createCardElement({ type: "thermostat", ...passthrough })`.
  - Weiterreichen von `hass`, `layout` und `preview`. `getCardSize` und `getGridOptions` kommen von der inneren Karte.
  - Neu erzeugt wird nur bei geänderter `passthrough`.
  - Pflichtschlüssel `entity` (sonst Fehler in `setConfig`). Hinweis, wenn `loadCardHelpers` fehlt.
  - Prüfen: In ha-dev sieht die Karte mit `entity`, `name: Büro` und `show_current_as_primary: true` aus wie eine Karte `type: thermostat` mit denselben Schlüsseln (Screenshot nebeneinander).
  - ⋮ öffnet die Detailansicht.
  - Am Regler wird nichts gedreht. Das würde über die AVM-Integration auf die Box schreiben.
- [x] 3.4 Zuordnung in der Karte:
  - Kandidaten aus `hass.entities`/`hass.devices`.
  - `unique_id` per `config/entity_registry/get` mit Cache auf Modulebene. Bei einem Fehler des Websocket-Aufrufs entfällt die AIN.
  - Hinweis bei `invalid`.
  - Prüfen: In ha-dev ordnet die Karte ohne `schedule_entity` den richtigen Sensor zu (AIN). Mit falschem `schedule_entity` erscheinen Hinweis und gesperrtes Symbol, mit richtigem `schedule_entity` gilt dieser.
- [x] 3.5 Symbol oben links:
  - 40×40 Pixel, Kalender-SVG, `aria-label` und `title` de/en, per Tastatur erreichbar.
  - Gesperrt mit Erklärung zu `schedule_entity`, Punkt bei ungespeicherten Änderungen.
  - Prüfen: Screenshots hell und dunkel bei 1280 und 360 Pixel zeigen das Symbol ohne Überdeckung von ⋮, Titel und Regler.
  - Tab erreicht das Symbol, Enter öffnet den Dialog.

## 4. Dialog und Editor (Design-Entscheidungen 5 und 6)

- [x] 4.1 Dialog mit `<dialog>`/`showModal()`:
  - Kopfzeile „Wochenplan“/„Weekly schedule“ mit ✕.
  - Schließen über ✕, Escape und Klick auf den Hintergrund, danach Fokus zurück auf das Symbol.
  - Unter 600 Pixel im Vollbild.
  - Eingebettete `fritz-thermostat-card` mit `entities: [<Sensor>]` ohne zweiten Rahmen (Variablen `--ha-card-*`). `hass` nur, solange der Dialog offen ist.
  - Prüfen: Playwright in ha-dev schließt den Dialog auf allen drei Wegen. Danach ist das aktive Element (durch die Shadow Roots) das Symbol.
  - Bei 360 Pixel füllt der Dialog die Fläche ohne waagrechtes Scrollen.
  - Zwischen Öffnen und Schließen ruft die Karte keine Aktion auf.
- [x] 4.2 Entwürfe behalten:
  - Getter `hasUnsavedChanges` an `fritz-thermostat-card`.
  - Das Element bleibt im geschlossenen Dialog und wird nur bei neuem Sensor neu erzeugt.
  - Markierung am Symbol nach dem Schließen.
  - Prüfen: In ha-dev einen Block verschieben, schließen, Punkt am Symbol prüfen. Wieder öffnen: Der Block ist verschoben, *Speichern*/*Verwerfen* stehen da. *Verwerfen* und schließen: Der Punkt ist weg.
  - Kein Aufruf von `set_schedule` dabei. Die Tests der bestehenden Karte (Node, Pytest) bleiben grün.
- [x] 4.3 Editor:
  - `ha-form` mit `entity` (Klima, Plattform `fritzbox`), `schedule_entity` (Sensor dieser Integration) und `name`.
  - Leere Werte entfernen, Rückfall ohne `ha-form` (`_forceFallback`).
  - `getStubConfig` mit der ersten Klima-Entität der AVM-Integration.
  - Prüfen: Im echten Bearbeiten-Dialog von ha-dev setzt die Auswahl `entity`, und das Leeren von `schedule_entity` entfernt den Schlüssel (YAML-Reiter).
  - Die Kartenauswahl schlägt eine AVM-Klima-Entität vor.
  - Der Rückfall zeigt die drei Felder.

## 5. Prüfung, Doku, Version

- [x] 5.1 Gesamtprüfung in ha-dev mit Playwright: helles und dunkles Theme, 1280 und 360 Pixel, deutsche und englische Oberfläche. Dazu eine AVM-Klima-Entität im Modus „Aus“, falls die Box einen solchen Regler hat, sonst nur in der Darstellung (offene Frage aus design.md).
  - Prüfen: Screenshots in `shots/` und eine Liste der Ergebnisse in `docs/fritzbox-timer-notes.md`, ohne echte Namen, AIN oder UID.
- [x] 5.2 README (en/de):
  - Abschnitt zur neuen Karte mit YAML-Beispiel. Klar benannte Voraussetzung: die AVM-Integration *FRITZ!SmartHome*; ohne sie gilt `fritz-thermostat-card`.
  - Erklärung der Zuordnung und von `schedule_entity`.
  - Anonymisierter Screenshot (`assets/dial.png`, `assets/dial.de.png`).
  - CHANGELOG `[0.5.0]`, `manifest.json` 0.5.0.
  - Prüfen: `pytest`, Node-Tests, ruff und `openspec validate --strict` sind grün, und die README-Bilder zeigen keine echten Raumnamen.
- [x] 5.3 Echttest mit Freigabe für ein genanntes Thermostat:
  - Plan sichern, im Dialog einen Block verschieben und speichern.
  - In der Fritzbox nachlesen, ob der Plan stimmt, danach den alten Stand zurückspielen.
  - Prüfen: Das Ergebnis steht in `docs/fritzbox-timer-notes.md`. Der Stand nach dem Rückspielen entspricht der Sicherung.
- [x] 5.4 Nutzertest auf gravitino: Die AVM-Integration *FRITZ!SmartHome* ist dort seit dem 30.11.2026 eingerichtet.
  - Den Stand des Branches bekommt gravitino nicht über den Marketplace, weil der nur Releases installiert. Claude kopiert ihn deshalb nur mit deiner Freigabe dorthin. Andernfalls testest du erst nach dem Release über den Marketplace.
  - Dann prüfst du die Karte auf dem Handy.
  - Prüfen: Deine Rückmeldung steht als Notiz bei dieser Aufgabe.
  - Notiz (30.11.2026): Claude hat den Stand des Branches (`de583c6`) mit Freigabe auf gravitino kopiert. Nutzer: „Funktioniert.“ Die Karte und der Dialog mit dem Wochenplan laufen auf dem Handy. Falsch waren nur die Raumnamen zweier Regler, weil die Räume getauscht wurden. Das löst der Nutzer, indem er die Regler physisch tauscht; an Karte und Integration ändert sich nichts.

## 6. Gruppen (Design-Entscheidung 8, ergänzt am 30.11.2026)

- [x] 6.1 `groupMembers` und `matchSchedules` in `model.js`.
  - Prüfen: neue Fälle in `tests/frontend/model.test.mjs` (Mitglieder aus `entity_id` oder `member_entities` ohne Dubletten und ohne die Gruppe selbst; Gruppe mit Sensor für jedes Mitglied → `group`; ein Mitglied ohne Sensor → `none`; mehrdeutig → `ambiguous`; `schedule_entity` als ID, als Liste und mit ungültigem Eintrag → `invalid` mit dem Eintrag). Grün mit `node --test 'tests/frontend/*.test.mjs'`.
- [x] 6.2 Option `linked` (und `title`) in `fritz-thermostat-card`: erster Raum ohne Auswahl, „Gilt für …“, Speichern, Temperaturen, Zeitplan-Chip, Urlaub und Abwesenheit für alle Räume, Hinweis bei Unterschieden.
  - Prüfen: in ha-dev mit abgefangenen Aufrufen (nichts erreicht die Box): `set_schedule`, `number.set_value` und `switch.turn_off` gehen an beide Räume, keine Häkchen „für alle Räume“, Hinweis bei abweichender Komfort-Temperatur. Ohne `linked` bleiben Raumauswahl, „Auch speichern für“ und `switch.toggle`.
- [x] 6.3 Regler-Karte: Gruppe erkennen, Sensoren aller Mitglieder zuordnen, `schedule_entity` als Liste, Dialog mit `linked`, Editor mit Gruppen und Mehrfachauswahl.
  - Prüfen: in ha-dev mit einer gesetzten Test-Gruppe aus zwei Reglern eines Zimmers: Symbol frei, Dialog mit Titel der Gruppe; mit ungültigem Eintrag in der Liste gesperrt mit Hinweis; einzelner Regler unverändert (`ain`); der Editor bietet die Gruppe an. 360 Pixel hell und dunkel ohne waagrechtes Scrollen.
- [x] 6.4 README (en/de), CHANGELOG.
  - Prüfen: `pytest`, Node-Tests, ruff und `openspec validate --strict` sind grün.
- [x] 6.6 Korrekturen nach dem ersten Test des Nutzers: Die Karte liest die Mitglieder auch aus `member_entities`, denn *Climate Group Helper* setzt `entity_id` nur mit der Option `expose_member_entities`. Beide Karten laden `model.js` mit ihrem `?v=` (Design-Entscheidung 1).
  - Prüfen: Node-Test für `member_entities`; `tests/test_frontend.py` prüft den Import mit Version. In ha-dev bekommt eine Testgruppe, die nur `member_entities` hat, beide Sensoren. `model.js` wird genau einmal mit `?v=` geladen, und beide Karten zeichnen.
- [x] 6.5 Nutzertest auf gravitino mit der Gruppe des Nutzers: Stand des Branches mit Freigabe kopieren, dann prüfst du auf dem Handy. Speichern aus dem Dialog schreibt auf beide Regler der Gruppe.
  - Prüfen: Deine Rückmeldung steht als Notiz bei dieser Aufgabe.
  - Notiz (30.11.2026): Beim ersten Test war das Symbol gesperrt, weil die Gruppe ihre Mitglieder nur in `member_entities` führt (behoben in 6.6). Claude hat den korrigierten Stand (`0bbe006`) mit Freigabe auf gravitino kopiert. Nutzer: „Ich habe getestet, soweit möglich.“

## Workflow follow-up

- Nach Abschluss: Spec nach `openspec/specs/thermostat-dial-card/` übernehmen und den Change archivieren (`/opsx:archive`).
- PR, Merge und Release v0.5.0 nur auf Anfrage.
