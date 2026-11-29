# Design

## Context

Das Repo enthält bisher nur das OpenSpec-Template (`.mise.toml`, `renovate.json`, `openspec-drift.yml`, `.claude/`). Die Integration kommt aus `tombrain/fritzbox-thermostat-presets` 0.1.3 (gelesen):

- `api.py`: `FritzSmartHomeApi._request()` loggt bei 401/403 einmal neu ein, wirft sonst für jeden Status ≥ 400 `FritzConnectionError` mit Status und Antworttext. `set_temperature()` schickt ein teilweises `PUT` auf `configuration/units/{UID}`; die Box übernimmt also offenbar nur die mitgeschickten Felder.
- `coordinator.py`: ein `DataUpdateCoordinator` pollt alle 60 s `overview/units`; bei Verbindungsfehlern behält er die letzten Daten. `entry.runtime_data` ist direkt dieser Coordinator.
- `number.py`: Geräte-Identifier ist `(DOMAIN, unit["ain"])`, `unique_id` ist `{UID}_{key}`.
- Tests: `pytest-homeassistant-custom-component`, `AiohttpClientMocker` für API-Tests, `mock_api`-Fixture patcht den Client.
- CI: `tests.yml` (ruff, pytest mit Python 3.14), `validate.yml` (hassfest, HACS), `release.yml`.

Die korrigierte OpenAPI-Datei und `SetWeeklyTimer()` in go-fritzbox-api bestätigen: `PUT` mit nur `{"timer": {"timerMode": "weekly", "weekly": [...]}}` genügt zum Schreiben.

## Goals / Non-Goals

**Goals:**
- Upstream-Merge so, dass weitere Upstream-Releases per `git merge upstream/main` kommen können.
- Umwandlung und Validierung als reine Funktionen ohne Home-Assistant-Abhängigkeit, vollständig unit-getestet.
- Möglichst kleine Änderungen an Upstream-Dateien; Neues in eigenen Dateien.

**Non-Goals:**
- Kein Schreiben von `timerMode` allein (Schalter kommt mit dem Entitäten-Change).
- Keine Unterstützung für Fritzbox-Gruppen (siehe Open Questions).
- Keine Optimierung der Anfragen (z. B. parallel oder gebündelt).

## Decisions

### 1. Upstream mit Historie mergen

`git remote add upstream …`, `git merge upstream/main --allow-unrelated-histories` auf einem Feature-Branch. Konflikte löse ich so:
- `README.md`: Upstream-README übernehmen und einen kurzen Abschnitt *Fork und Entwicklung* ergänzen (Zweck des Forks, OpenSpec-Workflow, Verweis auf Upstream). Der Template-Text entfällt, er steht im Template-Repo.
- `.gitignore`: Vereinigung beider Dateien.
- `.github/dependabot.yml` entfernen, weil Renovate aus dem Template dieselben Updates liefert. Zwei Bots würden doppelte PRs öffnen.
- `manifest.json`: `documentation` und `issue_tracker` zeigen auf den Fork, `@tycho991` kommt in `codeowners`. `version` bleibt bis zum Release unverändert.

*Alternative:* Snapshot kopieren. Verworfen, weil spätere Upstream-Merges dann manuell wären.

### 2. Erkundung mit `fritz_probe.py`

Neue Option `--put UID --json DATEI` sendet die Datei unverändert als `PUT` und gibt danach die Unit-Konfiguration aus. Damit lassen sich die offenen Punkte der Box ohne Integrationscode prüfen. Das Fixture landet anonymisiert (UID, AIN, Name ersetzt) unter `tests/fixtures/thermostat_config.json`. Die Upstream-`.gitignore` ignoriert `unit_*.json`, die Dumps der Erkundung bleiben dadurch automatisch lokal. Die Erkenntnisse kommen nach `docs/fritzbox-timer-notes.md`.

### 3. API-Erweiterung

- `get_unit_config(uid)` → `GET configuration/units/{uid}`.
- `set_weekly_timer(uid, entries)` → `PUT` mit genau `{"timer": {"timerMode": "weekly", "weekly": entries}}`.
- Neue Ausnahme `FritzRequestError(FritzConnectionError)` mit `status` und `body` für HTTP 4xx, die kein Zugriffsfehler sind. Sie erbt von `FritzConnectionError`, damit sich Coordinator und Entitäten aus Upstream unverändert verhalten. Die Aktionen können damit aber den Fehlertext der Box zeigen. `detail` bereitet das dokumentierte Fehlerformat `{"errors": [{code, field, message}]}` als `message (field)` auf und fällt sonst auf den Rohtext zurück.
- Zugriffsfehler sind 401/403 **und HTTP 400 mit Fehlercode 3001**. Laut anderen Projekten meldet die Box eine abgelaufene SID und fehlende Rechte so. Beide Fälle führen wie bisher zu einem erneuten Login und danach zu `FritzAuthError`. Das behebt nebenbei, dass sich die Integration nach einem Neustart der Box nicht neu anmelden würde (siehe `docs/fritzbox-timer-notes.md`).

### 4. `schedule.py`: Modell auf dem Wochenkreis

Intern arbeitet das Modul mit Komfort-Intervallen `[start, end)` in Minuten auf einem Kreis von 10080 Minuten.

- **Tagesformat → Fritz:** Fenster parsen (`HH:MM`, `24:00` nur als Ende, Raster 15). Ist das Ende kleiner als der Beginn, reicht das Fenster in den Folgetag, Sonntag läuft weiter in den Montag. Dann sortieren, Überlappungen ablehnen, sich berührende Intervalle zusammenfassen, auch über das Wochenende hinweg (Ende 10080 mit Beginn 0). Deckt ein Intervall die ganze Woche ab, entsteht `[comfort@0]`. Sonst entsteht pro Intervall `comfort@start` und `reduced@(end mod 10080)`, nach Zeit sortiert.
- **Fritz → Tagesformat:** sortieren, aufeinanderfolgende gleiche Presets zusammenziehen (robust gegen unerwartete Daten), Komfort-Zeiträume zyklisch bilden und an jeder Tagesgrenze teilen.
- **Validierung der Fritz-Liste** (immer vor dem Senden): Zeitbereich und Raster, keine Duplikate, gerade Anzahl außer `[comfort@0]`, höchstens 4 Komfort- und 4 Absenk-Einträge pro Tag (`time // 1440`), kein Plan nur aus Absenkung.
- Fehler sind eine `ScheduleError(ValueError)` mit `translation_key` und Platzhaltern (Tag, Fenster). Die Aktion wandelt sie in `ServiceValidationError` mit Übersetzung um.

Da beim Lesen an Mitternacht geteilt und beim Schreiben wieder zusammengefasst wird, ergibt *lesen → schreiben* dieselbe Liste, wie es die Spec verlangt.

*Alternative:* Fenster über Mitternacht beim Lesen am Starttag lassen (`"22:00-01:00"`). Verworfen, weil mehrtägige Komfort-Zeiträume (aus der Fritzbox-Oberfläche denkbar) dann nicht darstellbar wären.

### 5. Laufzeitdaten und Zeitplan-Coordinator

`entry.runtime_data` wird ein Dataclass `RuntimeData(presets, schedule)`. Das ändert in `number.py` und `diagnostics.py` je eine Zeile, ist aber der übliche HA-Weg.

`ScheduleCoordinator` lädt alle 10 Minuten für jede UID aus `presets.data` die Unit-Konfiguration, nacheinander, um die Box zu schonen. Bei `FritzConnectionError` für einzelne UIDs behält er deren letzten Stand. Beim Setup läuft er mit `async_refresh()` statt `async_config_entry_first_refresh()`, ein Fehler hier blockiert also Komfort/Eco nicht. Nach jedem erfolgreichen Schreiben folgt `await schedule.async_refresh()`, ohne Debounce.

### 6. Aktionen

- Registrierung in `async_setup` (nicht pro Config-Entry), Code in `services.py`, Beschreibung in `services.yaml` mit `target: device: integration: fritzbox_thermostat_presets` und `entity: integration: …`.
- Zielauflösung: `async_extract_referenced_entity_ids` liefert Geräte und Entitäten. Entitäten werden über die Entity-Registry auf ihr Gerät abgebildet. Geräte mit Identifier `(DOMAIN, ain)` und einem geladenen Config-Entry werden über `presets.data` auf die UID abgebildet. Mehrere Fritzboxen funktionieren, weil jedes Gerät seinen Entry kennt.
- `get_schedule`: `SupportsResponse.ONLY`, liest live mit `get_unit_config` und antwortet mit `{"thermostats": {device_id: {name, enabled, schedule}}}`.
- `set_schedule`: `SupportsResponse.OPTIONAL`. Der Plan wird einmal geprüft und umgewandelt, bevor eine Anfrage rausgeht. Dann folgt pro Thermostat: alten Stand lesen, im Log auf INFO festhalten, schreiben. Fehler werden gesammelt. Danach wird der Coordinator neu geladen. Gibt es Fehler, wirft die Aktion `HomeAssistantError` mit den gescheiterten Thermostaten, sonst antwortet sie mit `{"previous": {device_id: {...}}}`.
- Übersetzungen für Aktionen, Felder und Ausnahmen in `de.json` und `en.json`.

### 7. Entwicklungsumgebung

In `.mise.toml` kommt Python dazu, gleiche Minor-Version wie die CI (3.14), exakte Patch-Version bei der Umsetzung. Ein lokales `.venv` mit `requirements_test.txt`; ruff läuft wie in der CI.

## Risks / Trade-offs

- **Teil-`PUT` setzt andere Felder zurück** → An der eigenen Box widerlegt: Ein `PUT` nur mit `timer` lässt Komfort/Eco, Urlaub und Sommerzeitraum unverändert (`docs/fritzbox-timer-notes.md`).
- **Spec der Box weicht ab** (z. B. andere Zählweise der Wechsel pro Tag) → Fixture aus der echten Box, `docs/fritzbox-timer-notes.md`. Abweichungen führen zu einer Anpassung von `schedule.py` *und* der Spec.
- **Teilerfolg bei mehreren Zielen:** Wirft die Aktion einen Fehler, gehen die Antwortdaten mit `previous` verloren → Der alte Plan steht immer im Log; die Fehlermeldung verweist darauf.
- **Plan nur aus Absenkung wird abgelehnt**, obwohl der Nutzer das wollen könnte → Die Regel bleibt: Die Box antwortet auf eine leere Liste zwar mit HTTP 200, setzt dann aber `disabled` und löscht den Plan. Für „kein Plan“ gibt es den Schalter *Zeitplan aktiv* (`add-schedule-entities`).
- **Last auf der Box:** N zusätzliche `GET` alle 10 Minuten → bei typischen 3–8 Reglern unkritisch. Das Intervall ist eine Konstante in `const.py`.
- **Merge-Drift zu Upstream:** `runtime_data`-Umbau berührt Upstream-Dateien → klein halten. Beim späteren PR an Upstream ist genau diese Stelle zu erklären.

## Migration Plan

Die Installation über eine bestehende Upstream-0.1.3 ist ohne Migration möglich: Domain, Geräte-Identifier und `unique_id`s bleiben gleich, neue Aktionen kommen hinzu. Zurück geht es durch Neuinstallation von Upstream 0.1.3, auf der Box ändert sich dadurch nichts. Wurde ein Plan geschrieben, lässt er sich über `previous` aus der Antwort oder aus dem Log zurückspielen.

## Open Questions

- **Fritzbox-Gruppen:** Die Erkundung zeigt: Beim Nutzer steckt jeder Regler in einer Gruppe (`thermostatGroup`, auch mit nur einem Mitglied). Gruppe und Mitglied haben je einen eigenen `timer`. Schreiben auf das Mitglied klappt ohne Fehler, ändert den Timer der Gruppe nicht, und der Regler folgt seinem eigenen Timer. Dieser Change bleibt damit gültig. Offen ist, ob eine Änderung der Gruppe (etwa in der Fritzbox-Oberfläche, die den Plan der Gruppe zeigt) die Timer der Mitglieder überschreibt, und ob die Integration deshalb auf die Gruppe schreiben sollte. Das klärt ein eigener Change.
- ~~**Format der Fehlerantwort der Box**~~ An der eigenen Box bestätigt: `{"errors":[{message, field, code}]}` mit HTTP 400; `field` ist bei Timer-Fehlern z. B. `time` oder `weekly[0].temperaturePreset`. Eine ungültige SID ergibt HTTP 400 mit Code 3001 und beendet zusätzlich die gültige Sitzung desselben Benutzers. Die Aufbereitung aus Entscheidung 3 und der erneute Login bei 3001 passen dazu.
