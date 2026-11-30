# Design

## Context

Motivation und Umfang: siehe proposal.md. Anforderungen: siehe `specs/thermostat-card/spec.md`.

**Was die Karte vorfindet:** Alles, was sie zeigt, steht schon in den Zuständen der Entitäten aus 0.3.0. Neue Python-Logik für die Daten ist nicht nötig.

| Entität (translation_key) | Nutzen in der Karte |
| --- | --- |
| Sensor `schedule` | Zustand `comfort`/`eco`/`off`, Attribute `schedule` (Tagesformat), `next_change`, `next_phase`, `fritzbox_group` |
| Switch `schedule_enabled` | Chip *Zeitplan aktiv* |
| Binary Sensor `holiday_active` | Chip *Urlaub*, Attribute `periods` (ISO-Zeiten mit Zeitzone) und `temperature` |
| Number `comfort_temperature`, `eco_temperature`, `holiday_temperature` | Temperaturfelder, Grenzen aus `min`/`max`/`step` |

Das Attribut `schedule` ist nur von der Aufzeichnung ausgenommen, im Zustand für das Frontend steht es.

**Aktionen:**
- `set_schedule` (Antwort optional), `set_holiday`, `start_absence`, `end_absence` und `clear_holidays` nehmen eine Entität der Integration als Ziel und lösen sie auf den Regler auf.
- Naive Zeiten wie `"2026-12-20 08:00:00"` gelten in der Zeitzone von Home Assistant.
- Fehler kommen als `ServiceValidationError` oder `HomeAssistantError` mit `translation_key` und Platzhaltern.

**Home Assistant 2026.10, geprüft in `.venv`:**
- `homeassistant.components.http.StaticPathConfig(url_path, path, cache_headers)`, `hass.http.async_register_static_paths`.
- `homeassistant.components.frontend.add_extra_js_url(hass, url)` lädt ein ES-Modul in jede Seite des Frontends.
- Websocket `frontend/get_translations` mit `category` und `integration`.

**Werkzeuge:**
- Node 24 ist über `.mise.toml` gesetzt und lokal installiert.
- Google Chrome und Playwright-Browser liegen auf der Maschine, das Python-Paket `playwright` noch nicht.
- `ha-dev` läuft mit dem eingebundenen `custom_components`.

## Goals / Non-Goals

**Goals:**
- Kein Build-Schritt, keine Pakete von npm, keine Dateien aus einem CDN: Die ZIP des Releases enthält die Karte fertig.
- Die Regelprüfung der Karte stimmt nachweislich mit `schedule.py` überein.
- Die Karte übersteht Frontend-Updates: nur öffentliche Schnittstellen, keine internen Elemente außer `ha-form` im Editor, und auch das mit Rückfall.

**Non-Goals:**
- Keine eigene Datenhaltung in der Karte über das Bearbeiten hinaus. Der Stand der Box kommt immer aus den Entitäten.
- Kein Websocket-Abo und keine neue Aktion. Was die Karte braucht, liefert `hass` bei jeder Zustandsänderung.
- Keine Unterstützung für Browser ohne ES-Module und Custom Elements. Das Frontend von Home Assistant braucht beides selbst.

## Decisions

### 1. Auslieferung über einen statischen Pfad und `add_extra_js_url`

Neues Modul `frontend.py` mit `async_register_frontend(hass)`. `async_setup` ruft es einmal auf, nicht je Config-Entry:
- Es registriert `/fritzbox_thermostat_presets/frontend` → Ordner `frontend/` mit `cache_headers=False`.
- Es ruft `add_extra_js_url(hass, "/fritzbox_thermostat_presets/frontend/fritz-thermostat-card.js?v=<version>")` auf. Die Version liest es aus dem Manifest über `async_get_integration`.
- `manifest.json` bekommt `frontend` und `http` als `after_dependencies`, nicht als `dependencies`. Hassfest verlangt eines von beiden für die Importe.
  - Als harte Abhängigkeit müsste die Testumgebung das Frontend einrichten. Dort fehlt aber das Paket `home-assistant-frontend`, und jede Einrichtung schlüge fehl.
  - `async_register_frontend` registriert deshalb nur, wenn `frontend` geladen ist. Das ist in jeder Installation mit Oberfläche der Fall, und `after_dependencies` sorgt für die Reihenfolge.
- Das Frontend von 2026.10 ersetzt `window.customElements` durch einen Polyfill für Scoped Registries. Lädt das Modul vorher, was mit einem Service Worker im Cache leicht passiert, landet eine Definition im nativen Register. Lovelace meldet dann „Custom element doesn't exist“. Die Karte definiert ihre Elemente deshalb erst, wenn `home-assistant` definiert ist, im dann gültigen Register. Gefunden beim Test des Editors in `ha-dev`.

Der Parameter `?v=` erzwingt nach einem Update das neue Einstiegsmodul. Das Modul importiert `./model.js` ohne Parameter. Deshalb liefert der Pfad ohne langes Caching aus: Der Browser fragt nach und bekommt bei unveränderter Datei ein 304.

Die Karte trägt sich in `window.customCards` ein und erscheint so in der Kartenauswahl.

**Alternativen:**
- Ein Eintrag in den Lovelace-Ressourcen über die `lovelace`-Collection: greift nur im Storage-Modus und hinterlässt beim Entfernen der Integration einen toten Eintrag.
- Ein eigenes HACS-Plugin: zweites Paket, zweite Version, laut Plan nicht gewünscht.

`add_extra_js_url` ist der übliche Weg für Integrationen, die eine Karte mitbringen.

### 2. Zwei Module statt einer Datei

- `frontend/model.js`: reine Funktionen ohne DOM und ohne `hass`.
  - Wochenplan: Tagesformat ↔ Blöcke in Minuten, Einrasten, Verschieben, Länge ändern, Anlegen, Kopieren, Prüfen.
  - Urlaub: laufender und nächster Zeitraum, Zeiten für die Aktionen.
- `frontend/fritz-thermostat-card.js`: Karte und Editor als Custom Elements, importiert `model.js`.

Der Plan sah eine einzige Datei vor. Die Trennung macht die Logik mit `node --test` testbar, ohne Browser und ohne Pakete. Am Prinzip „kein Build-Schritt“ ändert sie nichts.

### 3. Gemeinsame Prüffälle für Python und JavaScript

Die Regeln existieren zweimal: in `schedule.py` und in `model.js`. Damit sie nicht auseinanderlaufen, liegen die Fälle in einer gemeinsamen Datei `tests/fixtures/schedule_rules.json`:
- Jeder Fall nennt einen Plan im Tagesformat und erwartet entweder „gültig“ oder einen Fehler mit `translation_key` und Tag.
- Ein Pytest läuft die Datei gegen `days_to_fritz` mit `validate_fritz`.
- Ein Node-Test läuft dieselbe Datei gegen `validate` aus `model.js`.

Die Fälle decken mindestens ab:
- Überlappung, fünf Blöcke an einem Tag, leerer Plan;
- Berühren über Mitternacht und über den Wochenwechsel, durchgehend Komfort;
- Zeit nicht im 15-Minuten-Raster.

Die Prüfung in `model.js` folgt dem Weg von `schedule.py`:
- Blöcke der Woche auf einen Kreis von 10080 Minuten legen.
- Berührende Blöcke zusammenfassen.
- Wechsel auf Komfort und auf Absenkung je Wochentag zählen.

Das Ergebnis ist der erste Verstoß, in derselben Reihenfolge wie in Python. Die Fehlertexte nimmt die Karte aus den Übersetzungen der Integration (Entscheidung 7). Damit lauten sie in Karte und Aktion gleich.

### 4. Ohne Framework: Custom Elements mit gezieltem Neuzeichnen

Ein Framework wie Lit müsste die Karte mitbringen oder aus internen Elementen des Frontends holen. Deshalb schreibt sie Vanilla Custom Elements mit Shadow DOM.

Damit Ziehen und Eingaben nicht durch Neuzeichnen verloren gehen, gilt:
- `set hass` vergleicht die Zustandsobjekte der Entitäten des gewählten Raums. Nur wenn sich eines geändert hat, zeichnet die Karte die betroffenen Bereiche neu: Kopf, Status, Raster, Temperaturen oder Urlaub.
- Die Bereiche entstehen aus Vorlagen-Strings mit konsequentem Escaping. Ereignisse hängen per Delegation am Shadow Root.
- Während eines Ziehvorgangs zeichnet die Karte nicht neu. Sie setzt nur Position und Breite des gezogenen Blocks und seine Zeitangabe.
- Formularfelder mit Fokus oder ungesendeter Eingabe bleiben beim Neuzeichnen unangetastet.

### 5. Zustand des Bearbeitens

Je Raum hält die Karte:
- `base`: das zuletzt aus dem Sensor übernommene Tagesformat;
- `draft`: Blöcke je Tag als `[start, end]` in Minuten, `null`, solange nichts geändert ist.

Daraus folgt:
- `dirty` gilt, solange `draft` von `base` abweicht.
- Kommt ein neues `schedule`, während `dirty` gilt, bleibt `draft` stehen, und ein Hinweis bietet „verwerfen und neu laden“ an.
- Nach erfolgreichem `set_schedule` wird `draft` verworfen. Den neuen Stand liefert der Sensor nach dem Neuladen der Integration.

### 6. Raster und Bedienung

**Aufbau:**
- Tage als Zeilen, Zeit waagrecht von 0 bis 24 Uhr, mit Stundenmarken alle 3 Stunden (auf dem Handy alle 6).
- Die Breite ergibt sich aus der Karte, eine Minute entspricht also einem Bruchteil der Breite. So passt das Raster ohne Scrollen auf 360 Pixel.

**Bedienung mit Maus und Touch** über Pointer Events mit `setPointerCapture`:
- Ziehen in der Mitte verschiebt den Block, Ziehen an den Rändern ändert Beginn oder Ende. Auf Touch sind die Griffe mindestens 24 Pixel breit.
- Während des Ziehens zeigt der Block seine Zeiten.
- Der Ziehweg wird in Minuten umgerechnet und auf 15 Minuten gerundet, die Länge bleibt beim Verschieben erhalten.
- `touch-action: none` gilt nur auf den Blöcken, sonst bliebe das Scrollen der Seite auf dem Handy hängen.

**Auswahl und Tastatur:**
- Ein ausgewählter Block zeigt darunter Beginn und Ende als Zeitfelder mit 15-Minuten-Schritt und eine Schaltfläche „Löschen“. Das macht genaues Einstellen auf dem Handy möglich.
- Jeder Block ist fokussierbar und hat eine Beschriftung wie „Montag 06:00 bis 08:00“.
- Pfeiltasten verschieben ihn, mit Umschalt-Taste ändern sie das Ende, Entf löscht ihn.

**Neuer Block:**
- Ein Doppelklick auf eine freie Stelle legt einen Block an, beginnend auf der abgerundeten Viertelstunde.
- Die Schaltfläche „+“ legt einen Block in die erste freie Stunde ab 06:00, sonst ab 00:00.
- Ist keine Stunde frei, ist „+“ gesperrt.

**Überlappungen** verhindert die Karte beim Ziehen nicht. Sie zeigt sie über die Regelprüfung an, wie es die Spec verlangt. So bleibt das Ziehen vorhersehbar.

### 7. Texte, Fehlermeldungen und Zeitzone

**Texte:**
- Die eigenen Texte der Karte liegen als kleines Wörterbuch de/en in `fritz-thermostat-card.js`.
- Die Sprache kommt aus `hass.locale.language`. Beginnt sie mit `de`, ist es Deutsch, sonst Englisch.

**Fehlermeldungen:**
- Die Texte der Integration lädt die Karte einmal je Sprache über `frontend/get_translations` (`category: "exceptions"`, `integration: fritzbox_thermostat_presets`).
- Bei einem abgelehnten Aufruf setzt sie `translation_key` und `translation_placeholders` des Fehlers in diesen Text ein.
- Fehlt der Schlüssel, zeigt sie `message`.
- Für die Prüfung beim Bearbeiten nutzt die Karte dieselben Schlüssel (`overlapping_windows`, `too_many_switches`, `no_comfort`, `not_on_grid`).

**Zeiten:**
- Angezeigte Zeiten formatiert `Intl.DateTimeFormat` mit `timeZone: hass.config.time_zone`.
- Gesendete Zeiten sind naiv als `YYYY-MM-DD HH:00:00` in derselben Zone, wie sie die Aktionen verstehen.
- Vorgaben wie „jetzt“, „morgen“ oder die nächste volle Stunde rechnet die Karte ebenfalls in der Zone von Home Assistant, nicht in der des Browsers.

### 8. Zuordnung der Entitäten eines Raums

- Zu jedem konfigurierten Sensor `schedule` sucht die Karte in `hass.entities` alle Einträge mit derselben `device_id` und `platform: fritzbox_thermostat_presets`.
- Sie ordnet sie über `translation_key` zu.
- Den Raumnamen liefert das Gerät, `name_by_user` vor `name`.
- Ohne `entities` nimmt sie alle Einträge mit `platform` dieser Integration und `translation_key: schedule`.

So muss niemand mehr als einen Sensor je Raum konfigurieren, und umbenannte Entitäten stören nicht.

### 9. Editor

**Mit `ha-form`:** Ist `ha-form` vorhanden, nutzt der Editor es mit einem Entity-Selector:
- `multiple: true`;
- Filter `integration: fritzbox_thermostat_presets`, `domain: sensor`. Die Integration hat nur einen Sensortyp, den Zeitplan.

**Ohne `ha-form`:**
- Ist das Element nach kurzem Warten nicht definiert, zeigt der Editor Checkboxen für alle gefundenen Zeitplan-Sensoren.
- Beide Wege senden `config-changed` mit `entities`.
- Die Karte liefert `getStubConfig` mit leerer Liste, also „alle Thermostate“.

### 10. Rückfragen in der Karte

`confirm()` blockiert und fehlt in manchen Umgebungen. Deshalb zeigt die Karte Rückfragen als Leiste in der Karte mit „Ja“ und „Abbrechen“:
- beim Raumwechsel mit ungespeicherten Änderungen;
- beim Entfernen eines Urlaubs.

### 11. Tests und Prüfung

**JavaScript:**
- Tests unter `tests/frontend/*.test.mjs`, ausgeführt mit `node --test 'tests/frontend/*.test.mjs'`, ohne Pakete.
- CI: neuer Job `frontend` in `tests.yml` mit `jdx/mise-action` und `install_args: node`. Die Version kommt damit aus `.mise.toml`.

**Python:**
- `tests/test_frontend.py` prüft den statischen Pfad und die eingetragene URL mit Version.
- Ein Test prüft, dass jeder Fehlerschlüssel der Karte in `translations/*.json` unter `exceptions` existiert.

**Oberfläche:**
- Prüfung in `ha-dev` per Playwright-Skript im Scratchpad: Screenshots hell und dunkel, 1280 und 360 Pixel breit, Ziehen eines Blocks.
- Das Skript läuft gegen den Testraum von `ha-dev`. Schreiben auf die Box nur nach Freigabe und mit benanntem Thermostat.
- Von Hand prüft der Nutzer die HA-App auf dem Handy.

## Risks / Trade-offs

- [Feldnamen von `hass.entities` wie `translation_key` und `platform` sind nicht als stabile API dokumentiert] → Die Karte prüft sie beim Laden. Fehlen sie, zeigt sie einen Hinweis und nutzt nur den Sensor `schedule`. Raster und Status gehen dann weiter, nur Temperaturen und Urlaub fehlen.
- [`ha-form` ist ein internes Element] → Rückfall auf Checkboxen (Entscheidung 9). Die Karte selbst nutzt keine internen Elemente.
- [Doppelklick funktioniert auf Touch-Geräten nicht überall] → Die Schaltfläche „+“ und die Zeitfelder des ausgewählten Blocks decken dasselbe ab.
- [15 Minuten sind auf 360 Pixel nur etwa 3 Pixel breit] → Einrasten, Zeitanzeige beim Ziehen und Zeitfelder für genaue Werte.
- [Die Regeln in `model.js` und `schedule.py` laufen auseinander] → gemeinsame Prüffälle (Entscheidung 3). Ändert sich eine Regel, schlägt einer der beiden Tests an.
- [Ohne langes Caching fragt der Browser bei jedem Laden nach] → Zwei kleine Dateien mit 304-Antwort. Das ist vernachlässigbar.
- [Wird die Integration entfernt, bleibt die URL bis zum Neustart eingetragen] → Der Pfad liefert danach 404. Das Frontend lädt die Seite trotzdem, und die Karte meldet sich als unbekannter Typ. Nach dem Neustart ist der Eintrag weg.

## Migration Plan

- Keine Migration. Wer die Integration aktualisiert, hat die Karte nach dem Neustart und muss sie nur in ein Dashboard einfügen.
- Ein Rückweg auf 0.3.0 entfernt die Karte wieder. Dashboards mit der Karte zeigen dann „Konfigurationsfehler“, sonst ändert sich nichts.

## Open Questions

Keine mehr.

- Ob das Frontend von 2025.3, der Mindestversion aus `hacs.json`, `translation_key` und `platform` in `hass.entities` liefert, ist geklärt: Ja. `homeassistant/helpers/entity_registry.py` von 2025.3.0 sendet beide Felder an das Frontend (`pl` und `tk`). Der Rückfall aus „Risks“ bleibt für den Fall, dass sich das ändert.
