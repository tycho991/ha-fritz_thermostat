# Tasks

## 1. Upstream übernehmen und Entwicklungsumgebung

- [x] 1.1 Feature-Branch anlegen, `upstream` auf `tombrain/fritzbox-thermostat-presets` setzen und `upstream/main` mit `--allow-unrelated-histories` mergen; prüfen: `git log` zeigt beide Historien, `custom_components/fritzbox_thermostat_presets/` ist vorhanden
- [x] 1.2 Konflikte nach Design-Entscheidung 1 lösen (README mit Abschnitt *Fork und Entwicklung*, `.gitignore` vereinigt, `.github/dependabot.yml` entfernt, `manifest.json` mit Fork-URLs und `@tycho991`); prüfen: `git status` sauber, `openspec-drift.yml` und `renovate.json` unverändert
- [x] 1.3 Python in `.mise.toml` pinnen (Minor wie CI, 3.14), `.venv` mit `requirements_test.txt` anlegen; prüfen: `pytest` läuft mit den Upstream-Tests grün, `ruff check` und `ruff format --check` ohne Befund

## 2. Erkundung am echten FRITZ!DECT 301 (braucht Zugriff auf die eigene Fritzbox)

- [x] 2.1 `tools/fritz_probe.py` um `--put UID --json DATEI` erweitern; prüfen: `--help` zeigt die Option, ein `PUT` mit unveränderter Komfort-Temperatur läuft gegen die Box ohne Fehler durch
- [x] 2.2 FRITZ!OS-Version notieren (mindestens 8.20), `--get` für einen 301 ausführen, Ausgabe lokal sichern und daraus anonymisiert `tests/fixtures/thermostat_config.json` erstellen (mit `timer` und `holidayPeriods`); prüfen: Datei ist gültiges JSON und enthält keine echte UID, AIN oder Raumnamen
- [x] 2.3 Per `--put` prüfen: (a) `PUT` nur mit `timer` lässt Komfort/Eco und Urlaub unverändert, (b) `timerMode: disabled` behält oder verwirft die `weekly`-Liste, (c) leere `weekly`-Liste wird akzeptiert oder abgelehnt, (d) Form der Fehlerantwort bei ungültigem Eintrag, (e) ob der 301 in einer Gruppe steckt, (f) Statuscode und Fehlercode bei ungültiger SID (erwartet: HTTP 400, Code 3001), (g) ob ein `GET` direkt nach dem `PUT` den neuen Plan zeigt; danach den Originalplan zurückschreiben; prüfen: Ergebnisse stehen in `docs/fritzbox-timer-notes.md`, Fritzbox-Oberfläche zeigt wieder den Originalplan
- [x] 2.4 Abweichungen aus 2.3 gegen Spec und Design abgleichen und beide bei Bedarf anpassen; prüfen: `openspec validate add-weekly-schedule-actions --strict` ist grün

## 3. API-Client

- [x] 3.1 `FritzRequestError(FritzConnectionError)` mit `status` und `body` einführen und in `_request()` für 4xx außer 401/403 werfen; prüfen: neuer Test in `tests/test_api.py` mit gemocktem 400 prüft Typ, Status und Text, bestehende Tests bleiben grün
- [x] 3.2 `get_unit_config(uid)` ergänzen; prüfen: Test mit dem Fixture aus 2.2 und URL-kodierter UID
- [x] 3.3 `set_weekly_timer(uid, entries)` ergänzen; prüfen: Test stellt sicher, dass der `PUT`-Body genau `{"timer": {"timerMode": "weekly", "weekly": [...]}}` ist

## 4. Umwandlung und Validierung (`schedule.py`)

- [x] 4.1 Parser und Tagesformat → Fritz-Liste nach Design-Entscheidung 4 umsetzen (Raster, `24:00`, Folgetag, Zusammenfassen inkl. Sonntag → Montag, `[comfort@0]`); prüfen: Tests in `tests/test_schedule.py` für alle Eingabe-Szenarien der Spec (Fr 22:00–01:00 → 7080/7260, So 20:00 + Mo 00:00–06:00 → 360/9840, fehlender Tag)
- [x] 4.2 Fritz-Liste → Tagesformat mit Teilung an Mitternacht; prüfen: Tests für die Lese-Szenarien der Spec (Beispielplan, Mo 22:00–Di 01:00, So → Mo, dauerhaft Komfort)
- [x] 4.3 Validierung der Fritz-Liste und `ScheduleError` mit `translation_key` und Platzhaltern; prüfen: Tests für Raster, fünften Wechsel an einem Tag, Überlappung, ungültiges Format, Plan ohne Komfort; jede Meldung nennt Tag bzw. Fenster
- [x] 4.4 Roundtrip-Test: Fritz-Liste → Tagesformat → Fritz-Liste ist identisch für das Fixture aus 2.2 und die Randfälle aus 4.2; prüfen: Test grün, `schedule.py` importiert nichts aus `homeassistant`

## 5. Laufzeitdaten, Zeitplan-Coordinator und Diagnostics

- [x] 5.1 `RuntimeData(presets, schedule)` einführen und `__init__.py`, `number.py`, `diagnostics.py` darauf umstellen; prüfen: `tests/test_number.py` und `tests/test_config_flow.py` unverändert grün
- [x] 5.2 `ScheduleCoordinator` mit 10-Minuten-Intervall (Konstante in `const.py`), sequentiellem Laden je UID, Beibehalten des letzten Stands bei Verbindungsfehlern, Setup per `async_refresh()`; prüfen: Tests für erfolgreiches Laden, Verbindungsfehler einer UID behält alten Stand, Fehler beim Setup lässt die Komfort/Eco-Entitäten verfügbar
- [x] 5.3 Diagnostics um die Zeitplan-Daten je UID erweitern; prüfen: Test zeigt `timer` in den Diagnosedaten und geschwärzte Zugangsdaten

## 6. Aktionen `get_schedule` und `set_schedule`

- [x] 6.1 `services.yaml` mit Ziel (Gerät/Entität dieser Integration) und Feld `schedule` sowie Übersetzungen für Aktionen, Felder und Ausnahmen in `de.json`/`en.json`; prüfen: hassfest (lokal per Docker oder in der CI) ohne Befund
- [x] 6.2 Zielauflösung in `services.py` (Gerät, Bereich, Entität → Config-Entry + UID, Ablehnung ohne Treffer); prüfen: Tests für Ziel über Gerät, Bereich, `number`-Entität und ein fremdes Gerät
- [x] 6.3 `get_schedule` mit `SupportsResponse.ONLY` und Live-Lesen; prüfen: Test für die Antwortstruktur `thermostats.<device_id>.{name, enabled, schedule}` und für `timerMode: disabled`
- [x] 6.4 `set_schedule` mit `SupportsResponse.OPTIONAL`: einmalige Prüfung vor jeder Anfrage, je Ziel alten Stand lesen und loggen, schreiben, Fehler sammeln, danach Coordinator neu laden; prüfen: Tests für Erfolg mit `previous`, Validierungsfehler ohne jeden API-Aufruf, HTTP 400 mit Fehlertext, 401/403 mit Rechte-Hinweis, Teilerfolg bei zwei Zielen, nicht lesbaren alten Stand (kein Schreiben), Coordinator-Refresh nach Erfolg
- [x] 6.5 README (de/en) um die beiden Aktionen mit YAML-Beispielen, das Tagesformat und die Regeln ergänzen; `CHANGELOG.md` mit Abschnitt *Unreleased*; prüfen: Beispiele im README entsprechen dem in 6.1 definierten Schema

## 7. Integrationsprüfung

- [ ] 7.1 Gesamte Testsuite und Linting; prüfen: `pytest`, `ruff check`, `ruff format --check` grün, CI-Workflows `Tests` und `Validate` auf dem Branch grün
- [x] 7.2 Echttest in der lokalen HA-Instanz (`ha-dev/docker-compose.yml`): `get_schedule` für einen 301, Plan per `set_schedule` ändern, in Fritzbox-Oberfläche und am Display prüfen, Komfort/Eco unverändert, dann mit `previous` zurückspielen; prüfen: Fritzbox zeigt wieder den Originalplan, Ergebnis in `docs/fritzbox-timer-notes.md` ergänzt

## Workflow follow-up

- Branch per Pull Request nach `main` mergen, sobald 7.1 und 7.2 erledigt sind.
- Change mit `/opsx:archive` archivieren; daraus entsteht `openspec/specs/weekly-schedule/spec.md`.
- Nächste Changes: Urlaub/Abwesenheit (Phase 4), Entitäten (Phase 5), Lovelace-Karte (Phase 6).
