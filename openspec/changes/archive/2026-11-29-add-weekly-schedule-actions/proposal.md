# Proposal

## Why

Den Wochenplan eines FRITZ!DECT 301 kann man heute nur in der Fritzbox-Oberfläche ändern. Home Assistant sieht ihn nicht und kann ihn nicht setzen, also auch nicht per Automation an Schichtdienst, Ferien oder Jahreszeit anpassen. Die REST API ab FRITZ!OS 8.20 kann den Timer lesen und schreiben, und *Thermostat Presets for Fritzbox* (tombrain, MIT) bringt Login und Polling dafür schon mit. Dieser Change baut darauf das Fundament und die ersten nutzbaren Aktionen (Phase 1–3 aus `Plan Zeitplan-Editor für FRITZ!DECT 301 in Home Assistant.md`).

## What Changes

- Upstream-Code von `tombrain/fritzbox-thermostat-presets` (Stand 0.1.3) mitsamt Historie in dieses Repo mergen. Domain `fritzbox_thermostat_presets` bleibt, damit ein späterer Pull Request an Upstream möglich ist. Template-Dateien (OpenSpec, mise, Renovate) bleiben erhalten.
- Erkundung am echten 301: Unit-Konfiguration samt `timer` auslesen, als anonymisiertes Test-Fixture sichern und das Verhalten der Box bei Timer-`PUT` dokumentieren.
- API-Client um das Lesen der Unit-Konfiguration und das Schreiben des Wochen-Timers erweitern.
- Neue Umwandlung zwischen der Timer-Liste der Fritzbox (Wochenminuten) und einem lesbaren Tagesformat (Komfort-Fenster je Wochentag) inklusive Prüfung der API-Regeln vor dem Senden.
- Neue Aktion `fritzbox_thermostat_presets.get_schedule`: liefert Plan und Aktiv-Status je Ziel-Thermostat als Antwortdaten.
- Neue Aktion `fritzbox_thermostat_presets.set_schedule`: ersetzt den kompletten Wochenplan eines oder mehrerer Thermostate, aktiviert den Timer und gibt den vorherigen Plan als Sicherung zurück.
- Zweiter Coordinator, der die Unit-Konfiguration je Thermostat alle 10 Minuten und sofort nach jedem Schreiben lädt. Diagnostics enthalten künftig auch die Timer-Daten.
- Komfort-/Eco-Entitäten, Config-Flow und Login bleiben im Verhalten unverändert.

Bewusst **nicht** in diesem Change (folgen als eigene Changes): Urlaub/Abwesenheit, Entitäten *Zeitplan*, *Zeitplan aktiv*, *Urlaub aktiv*, *Urlaubstemperatur*, Lovelace-Karte. API-Methoden für `timerMode` allein und für `holidayPeriods` kommen jeweils mit dem Change, der sie nutzt.

## Capabilities

### New Capabilities

- `weekly-schedule`: Wochenplan eines FRITZ!DECT-Heizkörperreglers aus Home Assistant lesen und ersetzen. Umfasst Tagesformat, Regelprüfung, Zielauswahl, Fehlermeldungen und Sicherung des vorherigen Plans.

### Modified Capabilities

Keine. Es gibt noch keine Specs; das übernommene Verhalten für Komfort/Eco bleibt unverändert und wird hier nicht nachträglich spezifiziert.

## Impact

- **Repo:** Merge der fremden Historie (`--allow-unrelated-histories`), Konflikte in `README.md` und `.gitignore`. Upstream bringt `dependabot.yml` mit, das Template nutzt Renovate.
- **Code:** `api.py`, `coordinator.py`, `__init__.py`, `diagnostics.py` erweitert; neu sind `schedule.py`, `services.py`, `services.yaml` sowie Übersetzungen in `translations/de.json` und `en.json`.
- **Tools:** `tools/fritz_probe.py` bekommt eine Option zum Senden von JSON (`PUT`) für die Erkundung.
- **Tests:** neue Tests für Umwandlung, API-Payloads, Aktionen; ein Fixture aus der echten Box.
- **Fritzbox:** zusätzliche `GET`-Anfragen auf `configuration/units/{UID}` (je 301 alle 10 Minuten); Schreiben braucht weiterhin das Recht *FRITZ!Box Einstellungen*.
- **Entwicklung:** Python-Umgebung für `pytest-homeassistant-custom-component` (bisher pinnt `.mise.toml` nur Node und OpenSpec).
