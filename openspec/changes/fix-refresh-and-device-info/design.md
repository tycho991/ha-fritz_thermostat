# Design

## Context

Motivation: siehe `proposal.md`.

- `ScheduleCoordinator._async_update_data` ruft am Ende `_async_load_devices` auf (`coordinator.py:221`). Jeder Schreibweg wartet auf `schedule.async_refresh()` und damit auch auf `overview/devices`.
- `async_update_device_registry` schreibt die Angaben in die Geräte-Registry; `__init__.py` ruft sie nach dem Anlegen der Plattformen noch einmal auf, weil die Geräte erst dann existieren.
- `thermostat_device_info` (`entity.py:16`) gibt immer `manufacturer="AVM"` mit. `default_manufacturer` ist seit HA 2026.9 abgekündigt (entfällt mit 2027.9) und scheidet aus.
- `ThermostatPresetNumber` nutzt `async_request_refresh()` mit 10 s Sperrzeit; alle anderen Schreibwege nutzen `async_refresh()`.
- Vier Stellen entpacken Kennungen als Paar: `services.py:131`, `coordinator.py:248`, `__init__.py:76`, `__init__.py:86`. Nur die erste sieht Geräte fremder Integrationen.

## Goals / Non-Goals

**Goals:**
- Lesen der Geräte vom Zeitplan trennen, ohne einen eigenen Zeitgeber zu bauen.

**Non-Goals:**
- Eine gemeinsame Basisklasse für die drei Coordinator.

## Decisions

### 1. Eigener `DeviceCoordinator`

Ein dritter `DataUpdateCoordinator` mit 10 Minuten Takt (`SCHEDULE_UPDATE_INTERVAL`) liest `overview/devices`. Seine Daten sind die Geräte nach UID; bei `FritzError` gibt er den letzten Stand zurück und protokolliert nur auf `debug`. `async_update_device_registry` zieht dorthin um und ist zugleich der Listener, der ihn pollen lässt. `RuntimeData` erhält `devices`; die Diagnostics lesen von dort.

Reihenfolge in `async_setup_entry`: Plattformen anlegen, Listener registrieren, dann `await devices.async_refresh()`. Der zusätzliche Aufruf nach den Plattformen entfällt, weil die Geräte beim ersten Lesen schon existieren.

*Alternativen:*
- `async_track_time_interval`: ignoriert die Einstellung „Abfrage deaktivieren“ des Config-Entry und muss selbst abgemeldet werden.
- Im `ScheduleCoordinator` nach Zeit entscheiden: ein Schreiben kurz nach Ablauf der 10 Minuten wartet dann doch auf die Geräte.

### 2. Hersteller nur aus der Registry-Aktualisierung

`thermostat_device_info` gibt keinen Hersteller mehr mit, die Registry behält ihn also beim Anlegen der Entitäten. `async_update_device_registry` schreibt den gemeldeten Hersteller; ist keiner gemeldet und am Gerät keiner eingetragen, schreibt sie „AVM“. Das gilt auch, wenn die Geräteübersicht nicht lesbar war.

*Alternative:* den Hersteller aus den geladenen Geräten in die `DeviceInfo` geben. Dann müssten die Geräte vor den Plattformen geladen sein, und bei einem Fehler fiele er wieder auf „AVM“.

### 3. Kennungen an einer Stelle

Neue Funktion `device_ains(device) -> set[str]` in `coordinator.py`: alle Kennungen mit genau zwei Teilen, deren erster `DOMAIN` ist. Alle vier Stellen nutzen sie.

### 4. `async_refresh()` in der Komfort-/Eco-Number

Wie bei den anderen Schreibwegen. Der Coordinator reiht Abfragen ein, jede beginnt also nach dem eigenen Schreiben.

*Alternative:* den geschriebenen Wert direkt in die Daten eintragen. Das zeigt einen Wert, den die Box gerundet oder verworfen haben könnte.

## Risks / Trade-offs

- **Verknüpfte Karten mit mehreren Reglern lösen je Regler eine Abfrage der Übersicht aus** → eine kleine Anfrage je Schreiben; bisher waren es zwei in 10 s.
- **Geräteseite zeigt direkt nach der Ersteinrichtung kurz kein Modell** → bis zur ersten Antwort der Geräteübersicht am Ende desselben Setups.
- **Die Geräteabfrage kann mit einem Schreiben zusammenfallen**, wenn `harden-box-connection` Anfragen nacheinander ausführt → höchstens einmal in 10 Minuten statt bei jedem Schreiben.

## Migration Plan

Keine Migration; die Registry-Einträge bleiben.
