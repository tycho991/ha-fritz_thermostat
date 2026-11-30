# Tasks

Grundlage ist `main` ab 0.3.0. Neue Python-Logik für die Daten entsteht nicht. Die Karte schreibt nur über vorhandene Aktionen und Entitäten. Die Prüfung in `ha-dev` schreibt auf die echte Box. Vorher fragt Claude nach Freigabe und nach dem Thermostat; eine frühere Freigabe gilt nicht.

## 1. Auslieferung (Design-Entscheidung 1)

- [x] 1.1 `frontend.py` mit `async_register_frontend(hass)`: statischer Pfad `/fritzbox_thermostat_presets/frontend` mit `cache_headers=False`, `add_extra_js_url` mit `?v=<version>`. Aufruf in `async_setup`, `manifest.json` um `frontend` und `http` ergänzen. Leeres Grundgerüst `frontend/fritz-thermostat-card.js`, das ein Element `fritz-thermostat-card` definiert und sich in `window.customCards` einträgt.
  - Prüfen: neue `tests/test_frontend.py` belegt Pfad, Ordner und URL mit der Version aus dem Manifest.
  - hassfest läuft grün.
  - In `ha-dev` liefert `GET /fritzbox_thermostat_presets/frontend/fritz-thermostat-card.js` die Datei, und die Karte erscheint in der Kartenauswahl.

## 2. Logik in `model.js` (Design-Entscheidungen 2 und 3)

- [x] 2.1 Wochenplan: Tagesformat ↔ Blöcke in Minuten (`24:00` als Ende), Zurückwandeln ins Tagesformat mit allen sieben Tagen, Einrasten auf 15 Minuten, Verschieben mit erhaltener Länge innerhalb des Tages, Ändern von Beginn oder Ende, Anlegen per Klickposition und per „+“ (erste freie Stunde ab 06:00, sonst ab 00:00, sonst keiner), Löschen und Tag kopieren.
  - Prüfen: `tests/frontend/model.test.mjs` mit `node --test 'tests/frontend/*.test.mjs'` deckt die Spec-Szenarien aus „Blöcke bearbeiten“ und „Tag kopieren“ ab: 06:00–08:00 um 37 Minuten → 06:30–08:30, Ende bei 09:10 → 09:15, 22:00–23:30 über das Tagesende → 22:30–24:00, Doppelklick 13:20 → 13:15–14:15.
  - Außerdem den Hin- und Rückweg für das Fixture `tests/fixtures/thermostat_config.json`.
- [x] 2.2 Regelprüfung `validate` nach dem Weg von `schedule.py`: Kreis über die Woche, berührende Blöcke zusammenfassen, Wechsel je Tag und Art zählen. Ergebnis ist der erste Verstoß mit `translation_key` und Tag.
  - Gemeinsame Fälle in `tests/fixtures/schedule_rules.json`: Überlappung, fünf Blöcke, leerer Plan, Berühren über Mitternacht und Wochenwechsel, durchgehend Komfort, Zeit nicht im Raster.
  - Prüfen: ein neuer Pytest gegen `days_to_fritz`/`validate_fritz` und ein Node-Test gegen `validate` laufen dieselben Fälle und sind grün.
- [x] 2.3 Urlaub: laufender und nächster Zeitraum aus `periods`, Zeiten im Format `YYYY-MM-DD HH:00:00` in einer gegebenen Zeitzone, Vorgaben (nächste volle Stunde, morgen 00:00), Formatieren von Datum und Uhrzeit mit Sprache und Zeitzone.
  - Prüfen: Node-Tests mit Zeitzone `Europe/Berlin` für einen Zeitraum über Silvester, einen laufenden Zeitraum und einen Tag mit Zeitumstellung.
- [x] 2.4 CI-Job `frontend` in `.github/workflows/tests.yml` mit `jdx/mise-action` (`install_args: node`) und `node --test 'tests/frontend/*.test.mjs'`.
  - Prüfen: Der Job läuft auf dem Branch grün.
  - Ein absichtlich falscher Fall im Fixture lässt Pytest und Node-Test fehlschlagen. Das prüfe ich nur lokal und nehme es wieder zurück.

## 3. Karte: Gerüst, Räume und Status (Design-Entscheidungen 4, 7 und 8)

- [x] 3.1 Konfiguration und Zuordnung:
  - `setConfig` mit `entities`, ohne Angabe alle Zeitplan-Sensoren der Integration nach Name.
  - Hinweis für falsche Einträge und für „kein Thermostat“.
  - Entitäten je Raum über `device_id` und `translation_key`, mit Rückfall auf nur den Sensor, wenn `hass.entities` die Felder nicht liefert.
  - Raumauswahl, bei einem Raum nur der Name.
  - Prüfen: Screenshot in `ha-dev` mit zwei Räumen, ohne Angabe und mit `light.kueche` im Eintrag zeigt die Fälle aus „Konfiguration der Karte“.
  - Die offene Frage aus design.md zu `hass.entities` in 2025.3 ist im Code des Frontends geprüft und das Ergebnis in design.md vermerkt.
- [x] 3.2 Sprache und Fehler:
  - Wörterbuch de/en.
  - Fehlertexte der Integration über `frontend/get_translations` laden und mit Platzhaltern füllen, Rückfall auf `message`.
  - Fehlerleiste in der Karte. Gesperrte Schaltfläche, solange ein Aufruf läuft.
  - Prüfen: Ein Pytest stellt sicher, dass jeder Fehlerschlüssel, den die Karte für ihre eigene Prüfung nutzt, in `translations/de.json` und `en.json` unter `exceptions` steht.
  - In `ha-dev` erscheint ein abgelehnter Aufruf auf Deutsch und nach Sprachwechsel auf Englisch.
- [x] 3.3 Status: Phase mit nächstem Wechsel, Chip *Zeitplan aktiv* (antippen ruft `switch.toggle`), Chip *Urlaub* (laufend bis …, nächster ab …, kein Urlaub).
  - Prüfen: Screenshot zeigt die Angaben aus dem Spec-Szenario „Plan aktiv, Urlaub geplant“ mit den Daten aus `ha-dev`.
  - Das Umschalten über den Chip ist Teil der Prüfung in 6.2.

## 4. Karte: Wochenplan (Design-Entscheidungen 5, 6 und 10)

- [x] 4.1 Raster aus `schedule`: Tage als Zeilen, Stundenmarken, Blöcke mit Zeiten, Hinweis bei leerem Plan, Kennzeichnung „nicht verfügbar“ bei `unavailable`.
  - Prüfen: Screenshots bei 1280 und 360 Pixel, hell und dunkel, ohne waagrechtes Scrollen.
- [x] 4.2 Bearbeiten:
  - Pointer-Ziehen für Verschieben und Ränder, Doppelklick und „+“ zum Anlegen.
  - Auswahl mit Zeitfeldern und „Löschen“, Tastatur (Pfeile, Umschalt, Entf), Beschriftungen für Screenreader.
  - „Tag kopieren“ mit Auswahl der Zieltage.
  - Prüfen: Das Playwright-Skript im Scratchpad zieht einen Block, ändert eine Länge und kopiert einen Tag. Der Entwurf zeigt danach die erwarteten Zeiten, die Box bleibt dabei unverändert.
- [x] 4.3 Prüfanzeige und Speichern:
  - Nach jeder Änderung `validate`, Tag markieren und *Speichern* sperren.
  - *Speichern* ruft `set_schedule` für den Raum und die ausgewählten weiteren Räume auf. *Verwerfen* stellt den Stand des Sensors wieder her.
  - Hinweis bei Änderung von außen. Rückfrage beim Raumwechsel mit ungespeicherten Änderungen.
  - Prüfen: Screenshot mit fünf Blöcken an einem Tag zeigt die Meldung und das gesperrte *Speichern*.
  - Das Speichern auf die Box ist Teil von 6.2.

## 5. Karte: Temperaturen, Urlaub und Editor (Design-Entscheidungen 7, 9 und 10)

- [x] 5.1 Temperaturfelder für Komfort, Eco und Urlaub mit `min`/`max`/`step` der Number, `number.set_value` beim Bestätigen, Platzhalter bei `unknown`.
  - Prüfen: Screenshot zeigt die drei Felder. Das Schreiben ist Teil von 6.2.
- [x] 5.2 Reiter Urlaub:
  - Liste aus `periods` mit Kennzeichnung „läuft“.
  - Formular Hinzufügen: Datum und volle Stunde, Temperatur, Pflichtfeld, solange keine Urlaubstemperatur bekannt ist. „Für alle Räume“.
  - Entfernen mit Rückfrage über `clear_holidays` mit dem Startdatum.
  - „Jetzt abwesend bis …“ und „Abwesenheit beenden“.
  - Prüfen: Screenshots ohne Zeitraum, mit geplantem und mit laufendem Zeitraum. Die Aufrufe sind Teil von 6.2.
- [x] 5.3 Editor mit `ha-form` und Entity-Selector, Rückfall auf Checkboxen, `getStubConfig`.
  - Prüfen: Im Dashboard-Editor von `ha-dev` lassen sich Räume auswählen, und die YAML zeigt `entities`.
  - Der Rückfall ist per Screenshot belegt, mit im Skript ausgeblendetem `ha-form`.
- [x] 5.4 README (en/de):
  - Abschnitt „Karte“ mit Beispiel-YAML, Funktionen, Bedienung auf Touch und Tastatur und einem Screenshot unter `assets/`.
  - Hinweis, dass kein Ressourcen-Eintrag nötig ist.
  - Prüfen: Das Beispiel-YAML funktioniert in `ha-dev`, wie es im README steht. Der Screenshot enthält keine echten Raumnamen.

## 6. Integrationsprüfung

- [x] 6.1 Gesamte Testsuite, `node --test 'tests/frontend/*.test.mjs'`, ruff, hassfest und `openspec validate add-thermostat-card --strict`. Prüfen: alles grün, auch die CI-Workflows auf dem Branch.
- [x] 6.2 Durchlauf in `ha-dev` nach Freigabe und mit benanntem Thermostat, höchstens etwa 5 Minuten. Vorher den Stand sichern, danach zurückspielen.
  - Plan in der Karte ändern und speichern, Zeitplan per Chip aus- und einschalten.
  - Eine Temperatur ändern.
  - Urlaub hinzufügen und entfernen, Abwesenheit starten und beenden.
  - Prüfen: Jeder Schritt steht auf der Box, wie das Skript sie liest. Die Rücksicherung gleicht der Sicherung. Ergebnisse als Tabelle in `docs/fritzbox-timer-notes.md`.
- [x] 6.3 Der Nutzer prüft die Karte in der HA-App auf dem Handy. Prüfen: seine Rückmeldung ist eingearbeitet oder als bekannte Einschränkung im README vermerkt.
  - Ergebnis: Der Nutzer hat die Karte am 29.11.2026 auf der produktiven Instanz (gravitino, HA 2026.11.3) ausprobiert und ohne Anmerkungen fortgesetzt; keine bekannte Einschränkung für das README.

## Workflow follow-up

- CHANGELOG `[0.4.0]`, Version in `manifest.json` auf 0.4.0.
- Change archivieren, Specs nach `openspec/specs/thermostat-card/` übernehmen.
- Pull Request, Merge und Release nur auf Wunsch des Nutzers.
