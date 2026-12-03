# Design

## Context

Motivation: siehe `proposal.md`.

- `FritzSmartHomeApi._request` (`api.py:173`) liest die gemeinsame `_sid`, setzt sie bei „Zugriff verweigert“ auf `None` und wiederholt einmal. Presets-Abfrage, Zeitplan-Abfrage und Aktionen laufen gleichzeitig.
- Eine Anfrage mit ungültiger SID beendet auf der Box auch die gültige Sitzung desselben Benutzers (`docs/fritzbox-timer-notes.md`, eigene Box).
- `json.loads` (`api.py:196`) steht außerhalb des `try`. `_solve_pbkdf2_challenge` wirft bei einer kaputten Challenge `ValueError`. `resp.text()` kann `UnicodeDecodeError` werfen, ebenfalls ein `ValueError`.
- `ThermostatPresetsCoordinator` gibt bei jedem `FritzConnectionError` `self.data` zurück (`coordinator.py:73`), `ScheduleCoordinator` je UID `previous[uid]` (`coordinator.py:212`), beide ohne Frist und mit einer Warnung je Abfrage.
- Meldet `_async_update_data` `UpdateFailed`, behält der `DataUpdateCoordinator` `data`, setzt aber `last_update_success = False` und protokolliert Beginn und Ende selbst nur einmal.

## Goals / Non-Goals

**Goals:**
- Das Sitzungsproblem an der Ursache lösen (keine Anfrage mit alter SID unterwegs, wenn es eine neue gibt), nicht durch mehr Wiederholungen.
- Fehlerarten an der Grenze `api.py` übersetzen, damit alle Aufrufer mit `except FritzError` auskommen.

**Non-Goals:**
- Prüfen, ob gültiges JSON die erwartete Struktur hat, abgesehen von der Unit-Konfiguration.
- Ein eigener Zustand „Box offline“ als Entität.

## Decisions

### 1. Eine Anfrage nach der anderen

`FritzSmartHomeApi` erhält einen `asyncio.Lock`. `_request` hält ihn über Anmeldung, Anfrage und Wiederholung und arbeitet in einer Schleife mit zwei Versuchen statt rekursiv (die Sperre ist nicht wiedereintrittsfähig). `login()` nimmt die Sperre nicht selbst; es wird nur innerhalb von `_request` und direkt in Tests aufgerufen. Wird eine Anfrage abgelehnt, ist keine andere mit der alten SID unterwegs: Die nächste nutzt schon die neue.

*Alternative:* nur die Anmeldung sperren und `_sid` nur verwerfen, wenn sie noch der benutzten entspricht. Eine verspätete Anfrage mit alter SID beendet dann trotzdem die neue Sitzung, und es bräuchte mehrere Wiederholungen, deren Zahl vom Zufall abhängt.

### 2. Fehler in `api.py` übersetzen

- `_request`: `ValueError` aus `resp.text()` und `json.loads` wird zu `FritzConnectionError` mit Methode und Pfad, ohne den Inhalt der Antwort.
- `login`: `ValueError` in die vorhandene `except`-Liste. Die `FritzConnectionError` für eine unbekannte Challenge bleibt.
- `get_unit_config`: Ist das Ergebnis kein `dict`, `FritzConnectionError`. `get_units`/`get_devices` behalten `or []`.

Der Config-Flow meldet solche Fehler dadurch als `cannot_connect` statt `unknown`.

### 3. Fristen nach Zeit, nicht nach Anzahl

Neue Konstanten in `const.py`: `MAX_AGE_PRESETS = 10 min`, `MAX_AGE_SCHEDULE = 25 min`.

- Presets-Coordinator: merkt sich den Zeitpunkt des letzten Erfolgs (`dt_util.utcnow()`). Bei `FritzConnectionError` gibt er `self.data` zurück, solange das Alter die Frist nicht überschreitet, sonst `UpdateFailed`.
- `ScheduleCoordinator`: Zeitpunkt je UID. Nach der Frist fehlt die UID in `data`; `ScheduleEntity.available` ist dann falsch. Ist kein Thermostat mehr lesbar, greift das vorhandene `UpdateFailed`. Auch `FritzAuthError` fällt hier unter die Frist, weil die erneute Anmeldung Sache des Presets-Coordinators ist.

25 Minuten liegen bewusst zwischen zwei Abfragen (20 und 30 Minuten), damit kleine Verschiebungen des Takts nichts ändern. Die zweite gescheiterte Abfrage behält den Stand, die dritte nicht mehr.

*Alternative:* Fehlversuche zählen. Abfragen nach einem Schreibvorgang zählten dann mit, und ein Nutzer, der während eines Ausfalls mehrmals schaltet, würde die Frist verkürzen.

Das Attribut `periods` von *Urlaub aktiv* bleibt bei Ausfall nur der Unit-Konfiguration stehen: Eine leere Liste würde „kein Urlaub“ behaupten. `temperature` ist dann leer.

### 4. Log

- Presets: Warnung beim ersten Fehler eines Ausfalls, danach `debug`, beim nächsten Erfolg innerhalb der Frist `info`. Nach der Frist protokolliert der `DataUpdateCoordinator` selbst.
- Zeitplan: dieselbe Regel je UID mit einer Menge der gerade gestörten UIDs, nach dem Muster von `_cleanup_failed`.

### 5. Tests

- `test_api.py`: zwei gleichzeitige Anfragen gegen einen Mock, der sich gültige SIDs merkt und bei falscher SID alle Sitzungen verwirft; genau eine neue Anmeldung, beide erfolgreich. Dazu HTML, leere Konfiguration, kaputte Challenge.
- Fristen mit `freezer` und `async_fire_time_changed`.

## Risks / Trade-offs

- **Eine hängende Anfrage verzögert andere um bis zu 10 s (Timeout)** → Die Sperre gilt je Anfrage, nicht je Abfragerunde; Aktionen reihen sich zwischen den Anfragen einer Zeitplan-Abfrage ein. Die Reihenfolge ist die des Eintreffens.
- **Automationen sehen nach 10 Minuten `unavailable`** → gewollt, im CHANGELOG unter *Changed*.
- **Ein langes FRITZ!OS-Update überschreitet die Frist** → die Entitäten sind kurz nicht verfügbar; nach dem Neustart der Box kommt der Stand von selbst zurück.

## Migration Plan

Keine Migration. Zurückrollen auf die Vorversion stellt das alte Verhalten her.
