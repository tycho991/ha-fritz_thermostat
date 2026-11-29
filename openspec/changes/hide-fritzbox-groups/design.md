# Design

## Context

- `FritzSmartHomeApi.get_thermostats()` liest `overview/units` und nimmt jede Unit mit `thermostatInterface`. Gruppen-Units (`isGroupUnit: true`, `unitType: thermostatGroup`) haben ebenfalls ein `thermostatInterface` und landen deshalb in `ThermostatPresetsCoordinator.data`.
- Alles andere hängt an diesen Daten: `number.py`, `sensor.py`, `switch.py`, der `ScheduleCoordinator` (eine Abfrage je UID) und die Zielauflösung in `services.py`.
- In derselben Antwort tragen Mitglieder `groupUid`, die Gruppen-Units ihren Namen (`docs/fritzbox-timer-notes.md`, eigene Box mit FRITZ!OS 8.51).
- Geräte werden über `(DOMAIN, ain)` identifiziert; eine Gruppe hat eine AIN der Form `grp…`.

## Goals / Non-Goals

**Goals:**
- Gruppen an genau einer Stelle herausfiltern, sodass alle Plattformen, der `ScheduleCoordinator` und die Aktionen unverändert bleiben.
- Keine zusätzliche Anfrage an die Box.

**Non-Goals:**
- Automatisches Löschen von Geräten, die die Box nicht mehr meldet. Das bleibt eine Entscheidung des Nutzers (*Gerät löschen*).
- Erkennen, ob Gruppe und Mitglied unterschiedliche Pläne haben.

## Decisions

### 1. Rohliste der Units und reine Hilfsfunktionen in `api.py`

- Neu ist `get_units()`: liefert die Liste aus `overview/units` unverändert.
- Neue reine Funktionen: `thermostats_from_units(units)` (Units mit `thermostatInterface`, ohne Gruppen, nach UID) und `groups_from_units(units)` (`{group_uid: name}`).
- Eine Unit gilt als Gruppe, wenn `isGroupUnit` wahr ist oder `unitType` `thermostatGroup` lautet. Das zweite Merkmal sichert ab, falls eine FRITZ!OS-Version `isGroupUnit` weglässt.
- `get_thermostats()` bleibt für den Config-Flow erhalten und nutzt `thermostats_from_units`.

*Alternative:* `get_thermostats()` liefert zusätzlich die Gruppennamen. Das ändert die Signatur, die Upstream und der Config-Flow nutzen.

### 2. Gruppennamen im Presets-Coordinator

`ThermostatPresetsCoordinator` ruft `get_units()` auf, speichert die Thermostate wie bisher als `data` und die Gruppennamen im Attribut `groups`. Bei einem Ausfall behält er wie bisher den letzten Stand, die Gruppennamen ebenfalls. Gruppen ändern sich selten; die 60-Sekunden-Abfrage hält sie ohne Mehraufwand aktuell.

### 3. Alte Gruppen-Geräte beim Setup entfernen

Nach der ersten Aktualisierung in `async_setup_entry` und vor dem Anlegen der Plattformen: Für jedes Gerät dieses Config-Entry, dessen `(DOMAIN, ain)` eine der gemeldeten Gruppen ist, wird der Config-Entry vom Gerät entfernt (`async_update_device(..., remove_config_entry_id=...)`). Home Assistant löscht dabei das Gerät und seine Entitäten, wenn keine andere Integration es nutzt.

*Alternativen:*
- Alle Geräte entfernen, die nicht in den Daten stehen: würde auch Regler löschen, die bei einer unvollständigen Antwort kurz fehlen.
- Am Präfix `grp` erkennen: nicht dokumentiert. Die Liste der gemeldeten Gruppen ist eindeutig.

### 4. *Gerät löschen*

`async_remove_config_entry_device` in `__init__.py` gibt `True` zurück, wenn keiner der Identifier des Geräts zu einem aktuell gemeldeten Regler gehört. Das deckt gelöschte Regler und auf der Box gelöschte Gruppen ab.

### 5. Attribut `fritzbox_group`

Der Sensor *Zeitplan* liest `groupUid` aus den Presets-Daten des Reglers und schlägt den Namen in `presets.groups` nach. Fehlt `groupUid` oder ist sie leer, ist das Attribut `None`. Der Sensor hört bisher nur auf den `ScheduleCoordinator`; der Gruppenname wird bei dessen Aktualisierungen mitgelesen, eine Gruppenänderung erscheint also spätestens nach 10 Minuten. Das reicht für ein Hinweis-Attribut.

*Alternative:* zusätzlich auf den Presets-Coordinator hören: zwei Coordinator an einer Entität, mehr Code für einen seltenen Fall.

### 6. Tests

- Das Fixture in `conftest.py` bekommt eine Gruppe mit dem Thermostat als Mitglied (Mock von `get_units`).
- Tests prüfen: keine Entitäten und kein Gerät für die Gruppe; ein vorab registriertes Gruppen-Gerät ist nach dem Setup weg, das Regler-Gerät bleibt; *Gerät löschen* klappt nur für nicht gemeldete Geräte; `fritzbox_group` mit und ohne Gruppe; `thermostats_from_units` und `groups_from_units` als reine Funktionen (auch nur mit `unitType`).
- Bestehende Tests bleiben grün; der Mock von `get_thermostats` wird durch `get_units` ersetzt, wo der Coordinator ihn nutzt.

## Risks / Trade-offs

- **Nutzer verlieren Gruppen-Entitäten (BREAKING)** → CHANGELOG und README nennen den Ersatz (Regler oder Bereich; `set_schedule` mit `area_id`).
- **Ältere FRITZ!OS ohne `groupUid` an den Mitgliedern** → `fritzbox_group` bleibt leer, sonst keine Auswirkung.
- **Gruppe auf der Box gelöscht, bevor das Update kommt** → Ihr Gerät wird nicht automatisch entfernt; es ist nicht verfügbar und lässt sich über *Gerät löschen* entfernen (Entscheidung 4).
- **Fritzbox-Oberfläche zeigt bei Mitgliedern den Plan der Gruppe** → bleibt bestehen; `fritzbox_group` und das README machen es sichtbar.

## Migration Plan

Nach dem Update entfernt das erste Setup die Gruppen-Geräte, die die Box noch meldet. Automationen, die Gruppen-Entitäten nutzen, muss der Nutzer umstellen. Zurückrollen auf die Vorversion legt die Gruppen-Geräte beim nächsten Setup neu an; Entitäts-IDs können dabei ein Suffix bekommen, wenn die alten IDs inzwischen vergeben sind.
