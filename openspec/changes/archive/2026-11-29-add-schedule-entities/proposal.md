# Proposal

## Why

Mit `add-weekly-schedule-actions` lässt sich der Wochenplan eines FRITZ!DECT 301 per Aktion lesen und ersetzen. In Dashboards und im Verlauf ist er aber unsichtbar, und ein- oder ausschalten lässt er sich weiterhin nur in der Fritzbox-Oberfläche. Die geplante Lovelace-Karte (Phase 6) braucht außerdem eine Entität, die den Plan als Zustand und Attribut bereitstellt. Dieser Change liefert die Entitäten für den Wochenplan aus Phase 5 des Plans. Die Urlaubs-Entitäten gehören zu Phase 4.

## What Changes

- Neuer Sensor **Zeitplan** je Thermostat:
  - Zustand ist die aktuelle Phase laut Plan: Komfort, Absenkung oder Aus (Plan deaktiviert).
  - Attribute: Plan im Tagesformat (wie bei `get_schedule`), Zeitpunkt des nächsten Wechsels und nächste Phase.
  - Der Zustand wechselt zu den Schaltzeiten selbstständig, ohne auf die nächste Abfrage der Box zu warten.
- Neuer Schalter **Zeitplan aktiv** je Thermostat: Ein bedeutet `timerMode: weekly`, Aus bedeutet `disabled` (volle manuelle Kontrolle am Thermostat).
- Home Assistant merkt sich je Thermostat den letzten gültigen Wochenplan dauerhaft, auch über Neustarts. Beim Einschalten schreibt der Schalter den Plan der Box oder, falls die Box ihn beim Ausschalten verworfen hat, den gemerkten Plan zurück. Ist keiner bekannt, gibt es eine verständliche Fehlermeldung, und es wird nichts geschrieben.
- Die gemerkten Pläne erscheinen in den Diagnostics.
- Übersetzungen de/en für die neuen Entitäten und Meldungen; README und CHANGELOG ergänzt.
- Die Aktionen, die Komfort-/Eco-Entitäten und der Config-Flow bleiben im Verhalten unverändert.

Bewusst **nicht** in diesem Change: Urlaubs-Entitäten (*Urlaub aktiv*, *Urlaubstemperatur*) und Aktionen für den Urlaub (Phase 4), die Lovelace-Karte (Phase 6) und Fritzbox-Gruppen.

## Capabilities

### New Capabilities

- `schedule-entities`: Entitäten, die den Wochenplan eines FRITZ!DECT-Heizkörperreglers in Home Assistant sichtbar und schaltbar machen. Umfasst den Sensor *Zeitplan* (aktuelle Phase, Plan, nächster Wechsel), den Schalter *Zeitplan aktiv* und das Merken des letzten Plans für das Wiedereinschalten.

### Modified Capabilities

Keine. `weekly-schedule` liegt noch im nicht archivierten Change `add-weekly-schedule-actions`, und seine Anforderungen ändern sich nicht. Die neuen Entitäten gehören zum Thermostat-Gerät und sind damit wie die Komfort-/Eco-Entitäten als Ziel der Aktionen nutzbar. Das deckt die bestehende Zielauswahl bereits ab.

## Impact

- **Abhängigkeit:** baut auf `add-weekly-schedule-actions` auf (`ScheduleCoordinator`, `schedule.py`, `set_weekly_timer`) und wird auf demselben Branch oder danach umgesetzt.
- **Code:** neu sind `sensor.py`, `switch.py`, `entity.py`, `icons.json` und ein Speicher für die letzten Pläne (`helpers.storage`). Erweitert werden `api.py` (Schreiben von `timerMode` mit optionaler Liste), `schedule.py` (aktuelle Phase und nächster Wechsel), `coordinator.py`, `services.py` (gemeinsame Fehlerbeschreibung), `__init__.py` (Plattformen, Speicher laden und beim Entfernen löschen), `diagnostics.py` und die Übersetzungen. `number.py` bleibt unverändert.
- **Fritzbox:** keine zusätzlichen Abfragen. Die Entitäten nutzen die Daten des `ScheduleCoordinator`. Schreibzugriffe nur beim Schalten, mit dem Recht *FRITZ!Box Einstellungen*.
- **Annahmen bis zur Erkundung:** Ob die Box die `weekly`-Liste bei `disabled` behält und ob sie `disabled` mit oder ohne Liste annimmt, ist nicht dokumentiert (siehe `docs/fritzbox-timer-notes.md`). Der Schalter funktioniert in beiden Fällen. Was beim Ausschalten genau gesendet wird, entscheidet die Erkundung aus `add-weekly-schedule-actions` (Task 2.3 b).
- **Zeitzone:** Die aktuelle Phase wird in der Zeitzone von Home Assistant berechnet. Das setzt voraus, dass die Fritzbox dieselbe Zeitzone nutzt.
- **Home Assistant:** neue Datei unter `.storage/` je Config-Entry. Sie wird beim Entfernen der Integration gelöscht.
