# Design

## Decisions

1. **Runden statt ablehnen:** Home Assistant rechnet bei Fahrenheit um und liefert dann regelmäßig Werte zwischen den Schritten.
2. **Gemerkte Werte beim Lesen runden,** damit Anzeige und Aktionen auch mit Daten früherer Versionen stimmen.
3. **Sicherung bei jedem Schreibfehler,** nicht nur bei Zeitüberschreitung: Sie schadet nie, und die Fälle lassen sich nicht sicher trennen.
