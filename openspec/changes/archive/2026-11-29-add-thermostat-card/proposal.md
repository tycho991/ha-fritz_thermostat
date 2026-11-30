# Proposal

## Why

Wochenplan, Temperaturen und Urlaub lassen sich seit 0.3.0 aus Home Assistant steuern, aber nur über Aktionen mit YAML in den Entwicklerwerkzeugen oder in Automationen. Einen Plan mit bis zu 28 Fenstern so zu bearbeiten ist mühsam und fehleranfällig, und die Daten stehen nur verstreut in Attributen. Eine eigene Karte macht Plan, Temperaturen und Urlaub je Raum auf einen Blick sichtbar und direkt bearbeitbar. Dieser Change ist Phase 6 des Plans und schließt ihn ab.

## What Changes

- Neue Lovelace-Karte `custom:fritz-thermostat-card`, die mit der Integration ausgeliefert wird. Sie liegt unter `custom_components/fritzbox_thermostat_presets/frontend/` als JavaScript-Module ohne Build-Schritt und ohne Abhängigkeiten. Die Integration stellt die Dateien bereit und lädt die Karte automatisch in jedem Dashboard. Ein eigenes HACS-Plugin und ein manueller Ressourcen-Eintrag sind nicht nötig.
- **Raumauswahl:** Die Karte zeigt einen von mehreren Räumen, gewählt oben in der Karte. Konfiguriert werden die Sensoren *Zeitplan*. Ohne Angabe nimmt sie alle Thermostate der Integration.
- **Reiter Wochenplan:**
  - Raster Montag bis Sonntag mit den Komfort-Blöcken.
  - Blöcke im 15-Minuten-Raster verschieben und in der Länge ändern. Ein Doppelklick oder die Taste „+“ je Tag legt einen neuen Block an, ein ausgewählter Block lässt sich löschen.
  - „Tag kopieren“ überträgt einen Tag auf andere.
  - Die Regeln der API prüft die Karte schon beim Bearbeiten: 15-Minuten-Raster, keine Überschneidung, höchstens 4 Wechsel je Art und Tag, mindestens ein Komfort-Block. Bei einem Verstoß zeigt sie den Tag und die Regel und sperrt *Speichern*.
  - *Speichern* ruft `set_schedule` auf, wahlweise auch für weitere Räume der Karte, *Verwerfen* stellt den Stand der Box wieder her.
- **Temperaturen:** Felder für Komfort, Eco und Urlaubstemperatur schreiben über `number.set_value` in die vorhandenen Entitäten.
- **Reiter Urlaub:**
  - Liste der Zeiträume aus dem Attribut `periods` von *Urlaub aktiv*.
  - Hinzufügen mit Beginn und Ende (Datum und volle Stunde) ruft `set_holiday` auf, Entfernen ruft `clear_holidays` für den Beginn dieses Zeitraums auf.
  - „Jetzt abwesend bis …“ ruft `start_absence` auf. Läuft ein Urlaub, steht dort stattdessen „Abwesenheit beenden“ (`end_absence`).
  - Beide Wege lassen sich wahlweise auf alle Räume der Karte anwenden.
- **Status:** Chips für *Zeitplan aktiv* (antippen schaltet den Schalter) und *Urlaub* (mit dem laufenden oder nächsten Zeitraum). Dazu die aktuelle Phase und der nächste Wechsel aus dem Sensor *Zeitplan*.
- **Visueller Karten-Editor** zur Auswahl der Thermostate.
- Texte auf Deutsch und Englisch nach der Sprache des Nutzers. Fehlermeldungen der Aktionen erscheinen in der Karte in seiner Sprache.
- Die Karte funktioniert im hellen und dunklen Theme und auf Handy-Breite.
- README, CHANGELOG und Version 0.4.0.

Bewusst **nicht** in diesem Change:
- neue Aktionen oder Entitäten. Die Karte nutzt ausschließlich, was es seit 0.3.0 gibt;
- ein Urlaubsende genauer als auf die volle Stunde. Die Box kennt nur volle Stunden;
- Sommerzeitraum, Vorlagen und Szenarien der Fritzbox (Plan: nicht im Umfang);
- eine Darstellung mehrerer Räume gleichzeitig in einer Karte. Dafür legt man mehrere Karten an.

## Capabilities

### New Capabilities

- `thermostat-card`: die mitgelieferte Lovelace-Karte. Umfasst Auslieferung und Registrierung, Konfiguration und Editor, Raumauswahl, Bearbeitung des Wochenplans mit Regelprüfung, Temperaturen, Urlaubsliste, Status und Fehleranzeige.

### Modified Capabilities

Keine. Die Karte ruft die Aktionen und Entitäten aus `weekly-schedule`, `schedule-entities`, `holiday-periods` und `holiday-entities` unverändert auf.

## Impact

- **Code:**
  - Neu:
    - `frontend/fritz-thermostat-card.js`: die Karte und ihr Editor als Web Components.
    - `frontend/model.js`: reine Logik für den Wochenplan (Umrechnung, Raster, Regeln) und den Urlaub, ohne DOM.
    - `frontend.py`: stellt den Ordner `frontend/` bereit und lädt die Karte in jedes Dashboard.
  - Erweitert:
    - `__init__.py`: ruft beim Start `frontend.py` auf.
    - `manifest.json`: Abhängigkeiten `frontend` und `http`, Version 0.4.0.
- **Tests:**
  - JavaScript-Tests für `model.js` mit `node --test`, ohne neue Pakete. CI bekommt dafür einen Job mit Node aus `.mise.toml`.
  - Python-Tests für die Registrierung.
  - Die Oberfläche selbst wird von Hand in `ha-dev` geprüft: Browser und HA-App, helles und dunkles Theme, Handy-Breite.
- **Fritzbox:** keine neuen Anfragen. Die Karte schreibt nur über die vorhandenen Aktionen und Entitäten, mit deren Prüfungen und Fehlermeldungen.
- **Home Assistant:**
  - Die Karte nutzt nur `hass.states`, `hass.entities`, `hass.callService` und `hass.callWS` zum Laden der Übersetzungen.
  - Der Editor nutzt das Formular-Element `ha-form` des Frontends, wie die meisten eigenen Karten. Fehlt es, fällt er auf eine einfache Liste zurück.
  - Mindestversion wie bisher 2025.3.
