# Proposal

## Why

Nach einem gescheiterten Schreiben zeigte Home Assistant bis zu 10 Minuten den alten Stand, obwohl die Box ihn übernommen haben konnte. Genannte Thermostate, die nicht erreichbar waren, fielen ohne Meldung weg. Ein falsches Passwort hieß fehlendes Recht und verdeckte andere Fehler. Komfort- und Eco-Werte zwischen den Schritten gingen an die Box. Auf älteren Home-Assistant-Versionen konnte eine wartende Abfrage neuere Daten durch ältere ersetzen.

## What Changes

- Nach jedem versuchten Schreiben wird neu geladen.
- Genannte, nicht erreichbare Thermostate gelten als gescheitert; nur über Bereich oder Label erfasste stehen im Log.
- Eigene Meldung für abgelehnte Zugangsdaten; die Rechte-Meldung nur, wenn alle Fehler Rechte betreffen.
- Komfort- und Eco-Temperatur werden auf 0,5 °C gerundet.
- Die Zeitplan-Abfrage liest den letzten Stand erst mit dem Lock.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `weekly-schedule`: Neuladen, nicht erreichbare Ziele.
- `box-connection`: Meldung bei abgelehnten Zugangsdaten.
- `preset-temperatures`: Schrittweite.

## Impact

- **Code:** `services.py`, `holiday_services.py`, `switch.py`, `number.py`, `coordinator.py`, `api.py`, Übersetzungen.
- **Tests:** `test_write_results.py`, `test_api.py`.
- **Nutzer:** Aktionen, die bisher gemeldet erfolgreich waren, können jetzt ein nicht erreichbares Thermostat melden.
