# Design

## Decisions

1. **Reihenfolge beim Drücken:** erst Fokus, dann prüfen, ob der Block noch im Dokument und bearbeitbar ist, dann `setPointerCapture`, zuletzt `_drag`. Der Druck selbst geht verloren, die Temperatur wird gesendet.
2. **`hass` an den geschlossenen Dialog nur bei einem Entwurf,** dazu ein Ereignis der eingebetteten Karte. Ohne Entwurf bleibt der geschlossene Dialog ohne Aufwand.
3. **Wiederholung frühestens nach 10 Sekunden,** weil Home Assistant sonst bei jeder Zustandsänderung anfragen würde. Eine Zuordnung über den Namen bleibt dabei nutzbar.
