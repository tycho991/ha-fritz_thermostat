# Proposal

## Why

Wochenplan, Komfort- und Eco-Temperatur lassen sich aus Home Assistant steuern, Urlaub und Abwesenheit aber nur in der Fritzbox-Oberfläche. Eine Automation wie „alle verlassen das Haus für mehrere Tage" oder „früher zurück" kann die Heizung deshalb nicht absenken oder wieder freigeben. Die Fritzbox verwaltet bis zu 4 Urlaubszeiträume je Thermostat selbst, die auch ohne Home Assistant laufen. Weil die Zeiträume ohne Jahreszahl gespeichert werden und die Box beendete Zeiträume nicht löscht (`deleteAfterEndActive` ist laut Spezifikation nicht umgesetzt), droht ein alter Urlaub im nächsten Jahr erneut zu greifen. Dieser Change ist Phase 4 des Plans und übernimmt die Urlaubs-Entitäten aus Phase 5.

## What Changes

- Neue Aktionen, jeweils für ein oder mehrere Thermostate (Gerät, Bereich oder Entität als Ziel):
  - **`set_holiday`**: Zeitraum mit Beginn und Ende (jeweils Datum und volle Stunde; ein reines Enddatum gilt bis Tagesende) und optional der Urlaubstemperatur hinzufügen.
  - **`start_absence`**: ab der aktuellen vollen Stunde abwesend bis zu einem Zeitpunkt oder einschließlich eines Datums; läuft schon ein Zeitraum, wird sein Ende verschoben.
  - **`end_absence`**: laufenden Zeitraum sofort entfernen, z. B. bei früherer Rückkehr.
  - **`clear_holidays`**: alle Zeiträume oder den Zeitraum mit einem bestimmten Beginn löschen.
- Prüfung vor dem Senden nach den Regeln der API: höchstens 4 Zeiträume, keine Überschneidung untereinander oder mit einem aktiven Sommerzeitraum, Beginn und Ende zur vollen Stunde, Zeitraum kürzer als ein Jahr, Ende in der Zukunft, Temperatur 8–28 °C in 0,5er-Schritten und Pflicht, solange für das Thermostat keine bekannt ist. Bei mehreren Zielen wird nichts geschrieben, wenn ein Thermostat die Prüfung nicht besteht.
- Die Integration ordnet jedem Zeitraum ein Jahr zu, merkt sich das dauerhaft und löscht beendete Zeiträume selbst von der Box.
- Die Box verwirft die Urlaubstemperatur, sobald keine Zeiträume mehr da sind. Deshalb merkt sich die Integration die letzte Urlaubstemperatur je Thermostat und nutzt sie für den nächsten Urlaub, wenn keine angegeben ist.
- Neuer Binary Sensor **Urlaub aktiv** je Thermostat aus `isHolidayActive`, mit den geplanten Zeiträumen als echte Daten und der Urlaubstemperatur als Attribute.
- Neue Number **Urlaubstemperatur** je Thermostat für die gemeinsame Temperatur aller Zeiträume bzw. für den nächsten Urlaub.
- Diagnostics um Urlaubszeiträume und gemerkte Jahreszuordnung erweitert; Übersetzungen de/en, README und CHANGELOG ergänzt.
- Echttest an einem freigegebenen Thermostat zum Verhalten der Box (siehe Impact).

Bewusst **nicht** in diesem Change:
- die Lovelace-Karte (Phase 6);
- automatischer Start über die Anwesenheitserkennung (das geht per Automation mit `start_absence`);
- ein Urlaubszustand im Sensor *Zeitplan*, der weiter die Phase laut Wochenplan zeigt;
- der Sommerzeitraum (`summerPeriod`), der nur gelesen und für die Überschneidungsprüfung genutzt wird.

## Capabilities

### New Capabilities

- `holiday-periods`: Urlaubszeiträume der Fritzbox aus Home Assistant setzen, verlängern, beenden und löschen. Umfasst Datumsumrechnung ohne Jahreszahl, Regelprüfung, Zielauswahl, Jahreszuordnung und das automatische Löschen beendeter Zeiträume.
- `holiday-entities`: Entitäten für den Urlaub eines Heizkörperreglers: Binary Sensor *Urlaub aktiv* mit den geplanten Zeiträumen und Number *Urlaubstemperatur*, dazu die Diagnostics.

### Modified Capabilities

Keine. Die neuen Aktionen nutzen dieselbe Zielauswahl wie `weekly-schedule`, deren Anforderungen sich aber nicht ändern. `schedule-entities` bleibt unverändert.

## Impact

- **Code:**
  - Neu:
    - `holiday.py`: reine Funktionen für Jahresminuten, Datum und Regeln.
    - `binary_sensor.py` mit der Entität *Urlaub aktiv*.
    - Ein Speicher für die Jahreszuordnung (`helpers.storage`).
  - Erweitert:
    - `api.py`: Schreiben von `holidayPeriods`.
    - `coordinator.py`: Jahreszuordnung und Aufräumen.
    - `holiday_services.py` (neu) und `services.yaml`: vier Aktionen; `services.py` gibt Zielauflösung und Fehlerbündelung weiter.
    - `number.py`: Urlaubstemperatur.
    - `__init__.py`: Plattform, Speicher laden und beim Entfernen löschen.
    - `diagnostics.py`, `icons.json` und die Übersetzungen.
- **Fritzbox:**
  - Keine zusätzlichen regelmäßigen Abfragen: Die Urlaubsdaten stecken in der Unit-Konfiguration, die der `ScheduleCoordinator` schon lädt, und `isHolidayActive` in `overview/units`.
  - Geschrieben wird bei jeder Aktion und, ohne Zutun des Nutzers, beim Löschen beendeter Zeiträume. Beides braucht das Recht *FRITZ!Box Einstellungen*.
- **Echttest am 29.11.2026** (Arbeitszimmer, Details in `docs/fritzbox-timer-notes.md`):
  - Ein `PUT` nur mit `holidayPeriods` lässt Komfort, Eco, Timer und Sommerzeitraum unverändert.
  - Ein Zeitraum ab der laufenden Stunde greift sofort. Wird der laufende entfernt, kehrt das Thermostat sofort zum Plan zurück. Das Gerät wird nicht gesperrt.
  - Abweichend von der Spezifikation ist `endTime` eine genaue Uhrzeit, nicht „bis Tagesende". Damit ist auch „abwesend bis 18 Uhr" möglich.
  - Ohne Zeiträume speichert die Box keine Urlaubstemperatur.
  - Nicht geprüft: ob die Box beendete Zeiträume selbst löscht. Das Aufräumen der Integration ist in beiden Fällen richtig.
- **Eigene Box:**
  - Keines der Thermostate hat eine Urlaubstemperatur hinterlegt (`mode: unknown`). Der erste Urlaub braucht daher eine Temperatur.
  - Mehrere Thermostate haben einen aktiven Sommerzeitraum vom 1. Juni bis 31. August, in den kein Urlaub fallen darf.
- **Zeitzone:** Jahresminuten werden in der Zeitzone von Home Assistant umgerechnet, wie beim Wochenplan.
- **Home Assistant:** neue Datei unter `.storage/` je Config-Entry, die beim Entfernen der Integration gelöscht wird.
