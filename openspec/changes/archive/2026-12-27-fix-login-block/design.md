# Design

## Decisions

1. **Merker im API-Client** statt Sonderfälle in jedem Coordinator: Er deckt Zeitplan-, Geräte- und Übersichtsabfrage sowie Aktionen ab. Neue Zugangsdaten laden den Config-Entry neu und erzeugen einen neuen Client.
2. **`BlockTime` nur aus der Challenge vor der Anmeldung:** Nach einer falschen Anmeldung meldet die Box selbst eine Sperre; die Antwort darauf unterscheidet also nicht zwischen beidem.

## Risks

- Dass die Box während der Sperre auch richtige Zugangsdaten ablehnt, ist nicht geprüft, weil der Test die eigene Box sperren würde. Dass die Challenge `BlockTime` enthält, ist an der eigenen Box geprüft (Wert 0).
