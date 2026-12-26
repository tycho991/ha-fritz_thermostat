# Design

## Context

`set_schedule` sichert je Thermostat den alten Plan und schreibt dann den neuen. Die Antwort `previous` geht verloren, sobald die Aktion eine Ausnahme wirft; Home Assistant kennt keine Antwort zu einer gescheiterten Aktion. Die API serialisiert nur einzelne Anfragen, nicht Lesen und Schreiben zusammen.

## Decisions

1. **Teilfehler mit Antwort statt Ausnahme.** Nur wenn die Antwort angefordert ist und mindestens ein Plan geschrieben wurde. Verworfen: die Sicherung in den Meldungstext schreiben (nicht per `response_variable` nutzbar); Zurückrollen (widerspricht *Ein Ziel von mehreren scheitert*, kann selbst scheitern). Die Karte fordert keine Antwort an und zeigt weiter die Meldung. Gescheiterte Thermostate stehen zusätzlich als Warnung im Log.
2. **`failed.<device_id>` mit `name` und `error`,** bei beiden Aktionen gleich, nur vorhanden, wenn etwas gescheitert ist. Bestehende Antworten bleiben unverändert.
3. **`timer_lock` je Config-Entry** im `ScheduleCoordinator`, gehalten je Thermostat um Lesen und Schreiben, im Schalter und in `set_schedule`. Das Neuladen liegt außerhalb. Vorbild ist `holiday_lock`.
4. **`_switches` filtert** Einträge, die kein Objekt sind oder keine ganzzahlige `time` haben, und alles, was keine Liste ist. Eine Stelle deckt Sensor, `get_schedule` und die Sicherung ab.

## Risks

- Eine Automation übersieht `failed` → README nennt das Feld am Beispiel.
