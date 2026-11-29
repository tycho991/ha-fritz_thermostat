# Proposal

## Why

Die Integration behandelt Fritzbox-Thermostatgruppen wie Thermostate: Jede Gruppe wird ein eigenes Gerät mit Komfort, Eco, Zeitplan-Sensor und Schalter. Das verdoppelt die Entitäten für jeden Raum und führt in die Irre, denn an der eigenen Box (`docs/fritzbox-timer-notes.md`) zeigte sich: Gruppe und Mitglied haben getrennte Timer, der Regler folgt seinem eigenen, und die Fritzbox-Oberfläche zeigt bei Mitgliedern nur den Plan der Gruppe. Gruppen in Home Assistant lassen sich besser mit Bereichen oder Helfern abbilden; `set_schedule` kann einen ganzen Bereich ansteuern.

## What Changes

- **BREAKING:** Fritzbox-Gruppen (`isGroupUnit: true`, `unitType: thermostatGroup`) erscheinen nicht mehr als Geräte. Ihre Komfort-/Eco-Entitäten, Zeitplan-Sensoren und Schalter entfallen. Wer bisher die Komfort-Temperatur einer Gruppe in Automationen nutzt, muss auf die Regler oder einen Bereich umstellen.
- Geräte und Entitäten von Gruppen aus älteren Versionen werden beim Einrichten der Integration aus der Registry entfernt.
- Ein Gerät, das die Box nicht mehr meldet (z. B. ein gelöschter Regler), lässt sich in Home Assistant über *Gerät löschen* entfernen.
- Regler in einer Gruppe bleiben normale Geräte. Aktionen und Schalter schreiben wie bisher nur auf den Regler.
- Der Sensor *Zeitplan* zeigt bei einem Regler in einer Gruppe den Namen der Gruppe als Attribut `fritzbox_group`, damit sichtbar ist, warum die Fritzbox-Oberfläche einen anderen Plan zeigen kann.
- README (de/en): Abschnitt zu Gruppen mit der Empfehlung, Räume über Bereiche abzubilden, und dem Hinweis zur Fritzbox-Oberfläche. CHANGELOG mit dem Breaking Change.

Bewusst **nicht** in diesem Change: Schreiben auf Gruppen, Synchronisieren von Gruppe und Mitgliedern, Gruppen als eigene Entitäten in Home Assistant (z. B. als Klima-Gruppe).

## Capabilities

### New Capabilities

- `fritzbox-groups`: Wie die Integration mit Thermostatgruppen der Fritzbox umgeht: Gruppen werden nicht als Geräte angelegt, alte Gruppen-Geräte werden entfernt, Mitglieder bleiben normale Regler und zeigen ihre Gruppe an.

### Modified Capabilities

Keine. `weekly-schedule` und `schedule-entities` liegen in noch nicht archivierten Changes, und ihre Anforderungen gelten für Regler weiter unverändert. Das neue Attribut `fritzbox_group` gehört zu `fritzbox-groups`.

## Impact

- **Code:**
  - `api.py`: Gruppen beim Ermitteln der Thermostate herausfiltern, Gruppennamen bereitstellen.
  - `coordinator.py`: Gruppennamen beim Presets-Coordinator ablegen.
  - `__init__.py`: veraltete Geräte beim Setup entfernen, `async_remove_config_entry_device`.
  - `sensor.py`: Attribut `fritzbox_group`.
  - `diagnostics.py`: Gruppennamen.
  - `number.py`, `switch.py`, `services.py` bleiben unverändert, sie sehen Gruppen einfach nicht mehr.
- **Fritzbox:** keine zusätzlichen Anfragen; die Gruppen stehen in derselben Antwort von `overview/units`.
- **Home Assistant:** Entitäten von Gruppen verschwinden nach dem Update. Der Config-Flow prüft weiter nur die Anmeldung.
- **Upstream:** Die Änderung betrifft Verhalten, das schon Upstream 0.1.3 hat (Komfort/Eco für Gruppen). Beim späteren PR an Upstream ist der Breaking Change zu erklären.
