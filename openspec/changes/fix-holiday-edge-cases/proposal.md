# Proposal

## Why

Das Code-Review fand drei Fehler bei den Urlaubszeiträumen, die Heizung und Daten direkt betreffen: Ein fast ein Jahr im Voraus geplanter Urlaub senkt die Heizung sofort ab, *Entfernen* in der Karte kann mehr Zeiträume löschen als bestätigt, und ein gerade beendeter Zeitraum blockiert einen neuen.

## What Changes

- Ein Zeitraum, der mehr als ein Jahr in der Zukunft endet, wird abgelehnt, auch wenn sein Beginn weniger als ein Jahr entfernt ist. Die Box kennt kein Jahr und würde ihn ein Jahr zu früh ausführen.
- `clear_holidays` nimmt bei `start` zusätzlich Datum **mit Uhrzeit** an und löscht dann nur den Zeitraum mit genau diesem Beginn. Ein reines Datum wirkt wie bisher.
- *Entfernen* in der Karte löscht nur den bestätigten Zeitraum.
- Beendete Zeiträume zählen bei Urlaubsaktionen nicht mehr mit (Höchstzahl, Überschneidung) und werden beim Schreiben gleich mit entfernt.
- README (de/en), Übersetzungen, `services.yaml`, CHANGELOG.

Bewusst **nicht** in diesem Change: bereits auf der Box gespeicherte Zeiträume reparieren, die mit dem alten Fehler angelegt wurden; eine Auswahl der Uhrzeit im Aktions-Editor von Home Assistant.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `holiday-periods`: Regel zum Vorlauf, Löschen mit genauem Beginn, Umgang mit beendeten Zeiträumen beim Schreiben.
- `thermostat-card`: *Entfernen* trifft genau einen Zeitraum.

## Impact

- **Code:** `holiday.py`, `holiday_services.py`, `services.yaml`, `translations/en.json`, `translations/de.json`, `frontend/fritz-thermostat-card.js`.
- **Tests:** `test_holiday.py`, `test_holiday_services.py`.
- **Schnittstelle:** `clear_holidays.start` akzeptiert zusätzlich ein Datum mit Uhrzeit. Bestehende Aufrufe bleiben gültig.
- **Nutzer:** Manche bisher angenommenen Zeiträume fast ein Jahr im Voraus werden abgelehnt.
