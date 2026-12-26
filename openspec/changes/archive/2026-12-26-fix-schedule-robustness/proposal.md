# Proposal

## Why

Ein Code-Review fand vier Fehler rund um den Wochenplan: Scheitert bei `set_schedule` eines von mehreren Thermostaten, geht die Sicherung der schon überschriebenen Pläne für den Aufrufer verloren. Der Schalter *Zeitplan aktiv* kann einen gleichzeitig geschriebenen Plan mit dem alten überschreiben. Ein fehlerhafter Eintrag im Timer der Box bringt Sensor und `get_schedule` zum Absturz. Ein einziger nicht lesbarer Thermostat verwirft bei `get_schedule` alle Ergebnisse.

## What Changes

- `set_schedule` mit angeforderter Antwort: Wurde mindestens ein Plan geschrieben und scheitert ein anderer, kommt die Antwort mit `previous` und `failed` statt einer Fehlermeldung. Ohne angeforderte Antwort oder ohne einen geschriebenen Plan bleibt es bei der Meldung.
- `get_schedule` liefert die lesbaren Thermostate und nennt die übrigen unter `failed`. Eine Meldung gibt es nur, wenn keiner lesbar ist.
- Schalter und `set_schedule` lesen und schreiben den Timer nacheinander, nicht verschränkt.
- Einträge ohne gültige Zeit werden beim Lesen ignoriert.
- README (de/en), CHANGELOG.

Bewusst **nicht** in diesem Change: bereits geschriebene Pläne bei einem Teilfehler zurückrollen; Schutz gegen gleichzeitige Änderungen in der Fritzbox-Oberfläche.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `weekly-schedule`: Antwort bei Teilfehlern, gleichzeitiges Schreiben.
- `schedule-entities`: unerwartete Einträge im Timer.

## Impact

- **Code:** `services.py`, `switch.py`, `coordinator.py`, `schedule.py`.
- **Tests:** `test_services.py`, `test_switch.py`, `test_schedule.py`.
- **Schnittstelle:** Neues Antwortfeld `failed`, nur bei Teilfehlern.
- **Nutzer:** Eine Automation mit `response_variable` läuft bei einem Teilfehler weiter und muss `failed` selbst prüfen.
