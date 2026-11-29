# Design

## Context

Mit `add-weekly-schedule-actions` gibt es:
- den `ScheduleCoordinator`, der je Thermostat alle 10 Minuten `configuration/units/{UID}` lädt und bei Fehlern den letzten Stand behält,
- `schedule.py` mit reinen Funktionen (Fritz-Liste ↔ Tagesformat, `validate_fritz`),
- `set_weekly_timer` im API-Client und die Aktionen in `services.py`.

Ein leerer Listener hält den Coordinator am Pollen, solange keine Entität ihn nutzt. Die Komfort-/Eco-Entitäten in `number.py` hängen am Presets-Coordinator und bauen ihr Gerät aus `(DOMAIN, ain)`.

Die Erkundung an der eigenen Box (Task 2.3 im vorigen Change, `docs/fritzbox-timer-notes.md`) zeigt: Die Box behält die `weekly`-Liste bei `disabled` und nimmt `disabled` mit und ohne Liste an. Ein `GET` direkt nach dem `PUT` zeigt den neuen Stand. Der gemerkte Plan bleibt trotzdem als Absicherung, etwa für andere FRITZ!OS-Versionen oder eine in der Fritzbox-Oberfläche gelöschte Liste.

## Goals / Non-Goals

**Goals:**
- Sensor und Schalter nutzen nur die Daten des `ScheduleCoordinator`. Dadurch gibt es keine zusätzlichen regelmäßigen Anfragen an die Box.
- Das Einschalten funktioniert unabhängig davon, ob die Box die Liste beim Ausschalten behält.
- `number.py` und das Verhalten der Aktionen bleiben unverändert. Das hält den Merge mit Upstream einfach.

**Non-Goals:**
- Den tatsächlichen Zustand des Thermostats abbilden (Urlaub, manuelle Änderung, Fenster offen, Boost). Der Sensor zeigt die Phase laut Plan.
- Thermostate, die nach dem Setup hinzukommen, ohne Reload aufnehmen. Das macht Upstream bei Komfort/Eco ebenso.
- Optimistische Zustände vor der Bestätigung durch die Box.

## Decisions

### 1. Phase und nächster Wechsel als reine Funktion in `schedule.py`

Eine neue Funktion bekommt die Fritz-Liste und die Minute der Woche und liefert die aktuelle Phase, die Minute des nächsten Wechsels und die nächste Phase. Sie normalisiert die Liste wie `fritz_to_days` (sortieren, aufeinanderfolgende gleiche Presets zusammenziehen) und sucht zyklisch den letzten Eintrag ≤ jetzt. `[comfort@0]` ergibt dauerhaft Komfort ohne nächsten Wechsel.

Der Sensor rechnet die Ortszeit von Home Assistant in die Minute der Woche um: `weekday × 1440 + Stunde × 60 + Minute`. `next_change` bildet er als **Wanduhrzeit**: Datum des Wochenbeginns plus Tage, dazu die Uhrzeit in der Zeitzone von Home Assistant. Die Box rechnet in Ortszeit und stellt die Sommerzeit selbst um.

*Alternativen:*
- Rechnen auf dem Tagesformat: mehr Umwandlungen, und die Teilung an Mitternacht erzeugt Scheinwechsel um 24:00.
- `jetzt + timedelta`: verschiebt die Wanduhrzeit an Tagen mit Zeitumstellung um eine Stunde.

### 2. Zeitgesteuerte Aktualisierung mit einem Timer auf `next_change`

Nach jedem Schreiben seines Zustands setzt der Sensor mit `async_track_point_in_time` einen Timer auf `next_change` und hebt den vorherigen auf. Das passiert bei neuen Daten vom Coordinator und im Timer-Callback selbst. Der Timer wird beim Entfernen der Entität aufgehoben.

*Alternative:* `async_track_time_change` jede Minute. Das bedeutet 1440 Aufrufe am Tag statt höchstens 56 pro Woche und bis zu eine Minute Verzögerung.

### 3. Entitäten

- **Basis:** `CoordinatorEntity[ScheduleCoordinator]`. Die Geräteinformation kommt aus einem kleinen Helfer in einer neuen Datei `entity.py`, mit denselben Identifiern `(DOMAIN, ain)` und demselben Namen aus den Presets-Daten. `number.py` bleibt unberührt.
- **Sensor:**
  - `unique_id`: `{uid}_schedule`, Übersetzungsschlüssel `schedule`.
  - Gerätklasse `ENUM` mit `options = ["comfort", "eco", "off"]`, die Zustände werden übersetzt.
  - Keine Entitätskategorie, weil er Hauptentität für Dashboard und Karte ist.
  - `schedule` steht in `_unrecorded_attributes`. Sonst würde jeder Phasenwechsel (`next_change` ändert sich) eine neue Attributzeile mit dem ganzen Plan in die Datenbank schreiben.
- **Schalter:**
  - `unique_id`: `{uid}_schedule_enabled`, Übersetzungsschlüssel `schedule_enabled`.
  - `EntityCategory.CONFIG`, wie Komfort/Eco.
- **Icons:** über `icons.json` (Kalender-Uhr für den Sensor, je ein Icon für Ein und Aus beim Schalter).
- **Verfügbarkeit:** beide Entitäten sind verfügbar, wenn der Coordinator verfügbar ist und Daten für ihre UID hat.

### 4. API: Timer-Modus mit optionaler Liste

Neu ist `set_timer(uid, mode, entries | None)`. Die Methode sendet `{"timer": {"timerMode": mode, "weekly": entries}}` und lässt `weekly` weg, wenn `entries` `None` ist. `set_weekly_timer` bleibt für `set_schedule` erhalten und ruft intern `set_timer(uid, "weekly", entries)` auf.

- **Einschalten:** sendet immer `weekly` mit Liste.
- **Ausschalten:** sendet `disabled` mit der aktuellen Liste, wenn die Box eine gültige liefert, sonst `disabled` ohne Liste. Die Recherche empfiehlt, die Liste immer mitzuschicken. Das Ergebnis von Task 2.3 b kann diese Wahl an genau einer Stelle ändern.

*Alternative:* `disabled` grundsätzlich ohne Liste senden. Das würde riskieren, dass die Box den Plan verwirft, falls sie die fehlende Liste als leer deutet.

### 5. Gemerkte Pläne im `ScheduleCoordinator` mit `helpers.storage.Store`

- **Speicherort:** `Store` mit dem Schlüssel `fritzbox_thermostat_presets.<entry_id>`, Version 1.
- **Inhalt:** `{uid: {"weekly": [...], "updated": <ISO-Zeit>}}`.
- **Laden:** einmal in `async_setup_entry`, vor der ersten Aktualisierung.
- **Aktualisieren:** Nach jedem Laden einer Unit übernimmt der Coordinator deren `weekly`-Liste, wenn sie nicht leer ist, `validate_fritz` besteht und sich vom gemerkten Stand unterscheidet. Das gilt unabhängig von `timerMode`, denn auch eine bei `disabled` behaltene Liste ist ein gültiger Plan.
- **Schreiben:** `async_save` nur bei einer Änderung. Das ist selten, eine Verzögerung lohnt nicht.
- **Löschen:** `async_remove_entry` in `__init__.py` löscht die Datei.
- **Quelle:** Gemerkt wird, was die Box liefert, nicht was Home Assistant schreibt. So sind auch Pläne aus der Fritzbox-Oberfläche erfasst.

*Alternativen:*
- `RestoreEntity` mit Zusatzdaten am Schalter: Diese hängen an der Entität. Sie gehen verloren, wenn die Entität deaktiviert oder gelöscht wird, und sind für Coordinator und Diagnostics schwer erreichbar.
- Nur im Speicher halten: Das übersteht keinen Neustart, und genau dann ist der gemerkte Plan oft nötig.

### 6. Ablauf beim Schalten

1. **Live lesen:** `get_unit_config(uid)`, wie bei der Sicherung in `set_schedule`. Die Daten des Coordinators können bis zu 10 Minuten alt sein, und eine Änderung in der Fritzbox-Oberfläche dazwischen darf nicht überschrieben werden.
2. **Liste wählen:** beim Einschalten nach Entscheidung 4 die Box-Liste oder die gemerkte, danach `validate_fritz`. Ist keine Liste bekannt, folgt ein `ServiceValidationError` mit dem Schlüssel `no_known_schedule`, und es wird nichts gesendet.
3. **Senden:** mit `set_timer`.
4. **Neu laden:** `await coordinator.async_refresh()`, damit Sensor und Schalter den Stand der Box sofort zeigen. Das debouncte `async_request_refresh` würde verzögern.
5. **Fehler:**
   - `FritzAuthError` → `HomeAssistantError` mit dem vorhandenen Schlüssel `schedule_missing_rights`.
   - Andere `FritzError` → neuer Schlüssel `switch_schedule_failed` mit `{error}`.

   Die lesbare Fehlerbeschreibung (`HTTP 400: message (field)`) wandert dafür aus `services.py` als öffentliche Funktion `describe_error` nach `api.py`. So nutzen Aktionen und Schalter dieselbe Funktion.

### 7. Leerer Listener bleibt

Sobald Sensor oder Schalter aktiv sind, pollt der Coordinator auch ohne den leeren Listener. Der Listener bleibt trotzdem. Deaktiviert jemand beide Entitäten, würde der Coordinator sonst nicht mehr pollen, der gemerkte Plan würde veralten, und die 10-Minuten-Aktualität aus `weekly-schedule` gälte nicht mehr. Der Listener kostet nichts.

### 8. Tests

- **`schedule.py`:** reine Unit-Tests für Phase und nächsten Wechsel, darunter alle Szenarien der Spec, der Wochenwechsel und dauerhafter Komfort.
- **Entitäten:** mit `freezer` und `async_fire_time_changed` in der Zeitzone `Europe/Berlin`, auch über einen Tag mit Zeitumstellung.
- **Schalter:** gegen den gemockten API-Client, mit Prüfung der gesendeten Payloads.
- **Speicher:** mit `hass_storage`, für Laden, Aktualisieren, Neustart und Entfernen.

## Risks / Trade-offs

- **Box und Home Assistant in verschiedenen Zeitzonen** → falsche Phase. Gegenmaßnahme: Das README nennt die Annahme. Die Fritzbox steht praktisch immer in derselben Zeitzone.
- **Phase laut Plan ≠ tatsächlicher Zustand** (Urlaub, manuelle Änderung, Fenster offen, Boost) → Das README erklärt das. Der Urlaubs-Change kann den Sensor später um eine Phase *Urlaub* ergänzen.
- ~~**Die Box lehnt `disabled` mit Liste ab oder verlangt eine Liste**~~ → An der eigenen Box widerlegt (FRITZ!OS 8.51): beides wird angenommen, die Liste bleibt erhalten. Die Payload aus Entscheidung 4 bleibt.
- ~~**`GET` direkt nach `PUT` zeigt noch den alten Stand**~~ → An der eigenen Box widerlegt: Der neue Stand ist sofort sichtbar.
- **Regler in Fritzbox-Gruppen** → Gruppe und Mitglied haben getrennte Timer, der Regler folgt seinem eigenen. Sensor und Schalter arbeiten daher korrekt auf dem Regler. Ob eine Änderung der Gruppe in der Fritzbox-Oberfläche die Mitglieder überschreibt, ist offen; das behandelt ein eigener Change.
- **Nicht existierende Uhrzeiten bei der Umstellung auf Sommerzeit** (02:00–03:00) → `zoneinfo` normalisiert auf die gültige Zeit. Der Wechsel erscheint dann um 03:00, wie ihn auch die Box ausführt.
- **Gemerkter Plan veraltet**, wenn Home Assistant längere Zeit aus war und der Plan inzwischen in der Fritzbox-Oberfläche geändert wurde → Das Einschalten nutzt zuerst die Liste der Box. Der gemerkte Plan greift nur, wenn die Box keine Liste hat.

## Migration Plan

Die neuen Entitäten erscheinen nach dem Update automatisch, zu migrieren ist nichts. Beim Zurückrollen auf eine ältere Version verwaisen die Entitäten in der Registry und die Datei unter `.storage/`. Beides ist harmlos und lässt sich über die Oberfläche bzw. durch Entfernen des Eintrags bereinigen.
