# Proposal

## Why

Ein Code-Review des gesamten Codes fand drei Schwächen im Umgang mit der Fritzbox: Nach dem Ablauf der Sitzung können sich gleichzeitige Anfragen gegenseitig abmelden, sodass Home Assistant trotz richtigem Passwort nach neuen Zugangsdaten fragt. Antworten, die kein JSON sind, reißen die ganze Abfrage oder eine Aktion mit. Und bei einem langen Ausfall der Box zeigen die Entitäten unbegrenzt alte Werte als gültig an.

## What Changes

- Anfragen an die Box laufen je Config-Entry nacheinander, samt Anmeldung und Wiederholung. Eine abgelaufene Sitzung führt damit zu genau einer neuen Anmeldung.
- Eine Antwort der Box, die sich nicht lesen lässt (kein JSON, leere Unit-Konfiguration, kaputte Login-Challenge), gilt als Verbindungsfehler und wird wie einer behandelt: letzter Stand bleibt vorerst, Aktionen melden sie je Thermostat.
- Der letzte Stand gilt bei Ausfällen nur noch befristet: Komfort/Eco und *Urlaub aktiv* 10 Minuten, Zeitplan und Urlaubstemperatur 25 Minuten. Danach sind die Entitäten nicht verfügbar, bis die Box wieder antwortet.
- Ein Ausfall steht einmal im Log statt bei jeder Abfrage.
- README (de/en) und CHANGELOG beschreiben das Verhalten bei Ausfällen.

Bewusst **nicht** in diesem Change: zusätzliche Wiederholungen bei Verbindungsfehlern, Einfluss anderer Programme mit demselben Fritzbox-Benutzer auf die Sitzung, Neuladen nach einem fehlgeschlagenen Schreiben.

## Capabilities

### New Capabilities

- `box-connection`: Wie die Integration mit Sitzungen, unlesbaren Antworten und Ausfällen der Fritzbox umgeht.

### Modified Capabilities

- `weekly-schedule`: Der letzte Stand der Zeitplan-Daten bleibt bei einem Ausfall befristet statt unbegrenzt erhalten.

## Impact

- **Code:** `api.py` (Sperre, Fehlerübersetzung), `coordinator.py` (Frist, Log), `const.py` (Fristen).
- **Tests:** `test_api.py`, `test_number.py`, `test_schedule_coordinator.py`.
- **Nutzer:** Entitäten werden bei Ausfällen über 10 bzw. 25 Minuten nicht verfügbar. Automationen, die sich auf den eingefrorenen Wert verlassen, sehen dann `unavailable`.
- **Fritzbox:** nicht mehr Anfragen als bisher, nie mehr als eine gleichzeitig.
