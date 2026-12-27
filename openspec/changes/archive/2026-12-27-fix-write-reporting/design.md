# Design

## Decisions

1. **Nur Genanntes wird zum Fehler** (Gerät oder Entität): Ein verwaistes Gerät in einem Bereich würde sonst jede Bereichsaktion scheitern lassen.
2. **Nicht erreichbare als `FritzError` in die vorhandene Fehlerliste,** damit Meldung und `failed` ohne Sonderweg stimmen.
3. **`FritzLoginError` als Unterklasse von `FritzAuthError`,** bestehende Behandlung bleibt gültig.
4. **Parallele Abfragen:** Home Assistant ab der hier geprüften Version 2026.10 führt sie nacheinander aus, die unterstützte Mindestversion 2025.3 nicht.
