# Design

## Context

Motivation: siehe `proposal.md`.

- `_save` (`fritz-thermostat-card.js:1267`) merkt sich nach dem Speichern das Zustandsobjekt des Sensors in `_awaitingSave`. `_syncDrafts` löscht den Entwurf, sobald das Objekt ein anderes ist, egal was sich geändert hat und was der Nutzer inzwischen bearbeitet hat.
- `set_schedule` fasst sich berührende Fenster zusammen. Entspricht das dem gespeicherten Plan, ändert sich der Sensor nicht, und der Entwurf bleibt.
- `sameDays` vergleicht Blöcke wörtlich; `validate` enthält das Zusammenfassen berührender Blöcke, auch über den Wochenwechsel, aber vermischt mit den Regeln.
- `FritzThermostatDial` hat kein `disconnectedCallback`; `_open` kehrt zurück, solange `_dialog.open` wahr ist. Ob ein entferntes `<dialog>` sein Attribut `open` behält, ist im Review aus dem Standard hergeleitet und nicht im Browser geprüft.
- Getestet wird im Frontend nur `model.js` (Node, ohne DOM).

## Goals / Non-Goals

**Goals:**
- Die Entscheidung, was nach dem Speichern mit dem Entwurf passiert, als reine Funktion in `model.js`, damit Node sie testet.

**Non-Goals:**
- Einen DOM-Testaufbau einführen.

## Decisions

### 1. `samePlan` in `model.js`

`samePlan(a, b)` vergleicht zwei Wochen nach ihren Komfort-Zeiträumen: Blöcke aller Tage als Wochenminuten, sortiert, berührende zusammengefasst, erster und letzter über Sonntag/Montag verbunden. `sameDays` bleibt für den Vergleich beim Bearbeiten: Würde der Entwurf schon beim Bearbeiten über `samePlan` verworfen, verschmölzen Blöcke, während der Nutzer sie noch verschiebt.

### 2. Entscheidung nach dem Speichern

`_awaitingSave` hält je Raum `{before, saved}`: den Plan des Sensors vor dem Speichern und den gespeicherten Plan. Eine reine Funktion `afterSave({before, saved, current, draft})` liefert:

| Lage | Ergebnis |
|---|---|
| `current` fehlt (Sensor nicht verfügbar) | `wait` |
| `current` ergibt den Plan `before` und nicht `saved` | `wait` |
| sonst (Plan eingetroffen), `draft` entspricht wörtlich `saved` | `drop` |
| sonst, `draft` weicht von `saved` ab | `rebase` |

`drop` löscht Entwurf und Merker, `rebase` setzt `draft.base` auf den aktuellen Plan und löscht nur den Merker. `_syncDrafts` wendet das an; `_save` trägt nur noch den Merker ein und ruft `_syncDrafts` auf, der bisherige Sonderfall für einen schon geänderten Sensor entfällt. Ein anderer Plan als `before` und `saved` (Änderung von außen) gilt ebenfalls als eingetroffen. Ist der Entwurf beim Eintreffen schon verworfen, wird nur der Merker gelöscht.

*Alternative:* den Entwurf direkt nach dem Speichern löschen. Das Raster zeigte dann bis zum Eintreffen kurz den alten Plan, und bei einer ausgefallenen Abfrage danach bis zu 10 Minuten.

### 3. Dialog beim Entfernen schließen

`disconnectedCallback` schließt den Dialog, wenn er offen ist. `_closed` setzt den Fokus nur, wenn die Karte noch im Dokument ist, sonst spränge der Fokus nach der Rückkehr. `_open` bricht nach dem Warten auf die Kartendefinition ab, wenn die Karte inzwischen nicht mehr im Dokument ist (`showModal` würde sonst werfen).

Auch ein bloßes Umhängen im DOM (Neuanordnung des Layouts) schließt damit den Dialog. Er wäre dabei ohnehin nicht mehr modal; der Entwurf bleibt erhalten.

*Alternative:* in `connectedCallback` aufräumen. Dann liefe der Dialog in der Zwischenzeit mit offenem Zustand weiter und bekäme `hass`.

## Risks / Trade-offs

- **Speichern gelingt, die Abfrage danach scheitert** → die Leiste bleibt bis zur nächsten Abfrage sichtbar (höchstens 10 Minuten); das entspricht dem Wissensstand der Karte.
- **Dialog schließt bei Neuanordnung des Layouts** (z. B. Drehen des Handys) → in der Browserprüfung ansehen; der Entwurf geht nicht verloren.

## Migration Plan

Keine. Die Karten laden `model.js` mit ihrer Version, ein gemischter Stand ist ausgeschlossen.
