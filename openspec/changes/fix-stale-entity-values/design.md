# Design

## Decisions

1. **Immer `async_refresh` nach dem Setzen,** auch ohne Zeiträume. Es liest nur. Verworfen: den gemerkten Wert vorziehen, weil dann eine Änderung in der Fritzbox nicht mehr gewinnt.
2. **Attribute aus dem Stand des Coordinators ableiten:** unbekannt, wenn `last_update_success` falsch ist oder die UID in `data` fehlt. Verworfen: `periods` beim Verwerfen löschen, weil die Liste auch von Aktionen gepflegt wird und eine leere Liste „kein Urlaub“ bedeutet.
3. **Karte:** `periods`, das keine Liste ist, gilt als unbekannt; Liste und Chip zeigen „nicht verfügbar“.
