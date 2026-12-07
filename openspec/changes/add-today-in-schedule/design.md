# Design

## Context

Motivation: siehe `proposal.md`.

- `_render()` (`fritz-thermostat-card.js:664`) baut die Abschnitte als HTML-Strings und ersetzt einen Abschnitt nur, wenn sich sein String geändert hat (`this._sections`). Ein neuer String für `body` ersetzt das ganze Raster samt Fokus und laufendem Ziehen.
- `_renderSchedule()` (`:795`) legt Achse, Kürzel, Spur und Werkzeuge in ein Grid mit drei Spalten (`2.2em 1fr auto`), alle Elemente automatisch platziert. Die erste Zeile ist die Achse.
- Die Achse hat auf schmalen Karten (`_narrow`, unter 460 px) die Zahlen 0, 6, 12, 18 und 24, sonst alle drei Stunden. `_trackWidth` kennt die Breite einer Spur.
- `model.zonedParts(ms, timeZone)` (`model.js:272`) liefert Jahr, Monat, Tag, Stunde und Minute in einer Zeitzone. `_timeZone` (`:455`) nimmt `hass.config.time_zone`.
- `model.WEEKDAYS` beginnt mit Montag (Index 0).
- Beim Ziehen eines Blocks verhindert `if (!this._drag) this._render()` das Neuzeichnen.

## Goals / Non-Goals

**Goals:**
- Heute und jetzt auf einen Blick, in beiden Themes und ab 360 px Breite.
- Der Minutentakt darf nie das Raster ersetzen, nur Position und Text des Markers ändern.

**Non-Goals:**
- Option zum Abschalten (kommt dazu, falls jemand sie braucht).
- Abdunkeln der vergangenen Zeit, Hervorhebung des laufenden Blocks.
- Anzeige in der Karte mit Regler außerhalb des Dialogs.

## Decisions

### 1. Zeit in der Zeitzone von Home Assistant

Neu in `model.js`:

```js
/** {day, minute} of a moment in a time zone: day 0 = Monday, minute 0–1439. */
export function weekdayMinute(ms, timeZone)
```

Wochentag aus `zonedParts` über `new Date(Date.UTC(year, month - 1, day)).getUTCDay()`, umgerechnet auf Montag = 0. Die Funktion hat keinen Zustand und lässt sich mit `node --test` prüfen, auch um Mitternacht und bei der Zeitumstellung.

*Alternative:* `new Date().getDay()` im Browser. Bei einem Handy auf Reisen oder einem Dashboard in einer anderen Zeitzone als der Server stimmt dann der Tag nicht mit dem Zeitplan-Sensor überein.

### 2. Der heutige Tag steht im HTML, die Uhrzeit nicht

- `_renderSchedule()` bekommt den heutigen Wochentag aus `weekdayMinute(Date.now(), this._timeZone).day` und schreibt ihn ins HTML: Klasse `today` an `.day` und `.track`, `aria-current="date"` an der Spur, dazu das Band. Der String ändert sich damit einmal am Tag.
- Die Minute steht **nicht** im HTML. Nach jedem `_render()` setzt `_placeNow()` am `.grid` die CSS-Variable `--now` (Prozent des Tages), schreibt die Uhrzeit in die Marke und blendet Achsenzahlen aus. Weil `_render()` das Raster nur bei einem neuen String ersetzt und `_placeNow()` danach immer läuft, stimmt der Marker auch nach einem Ersetzen.

*Alternative:* Minute im HTML. Dann ersetzt jede Minute den Abschnitt `body`: ein Block mit Tastaturfokus verliert ihn, und ein Ziehen, das über einen Minutenwechsel läuft, bricht ab.

### 3. Aufbau im Raster

- Kürzel, Spur und Werkzeuge bekommen eine feste Zeile (`grid-row: n`, Achse = 1, Montag = 2). Das Band ist ein eigenes Element mit `grid-row: n; grid-column: 1 / -1` vor den drei Elementen der Zeile, mit `z-index: 0`; die Elemente der Zeile liegen mit `position: relative; z-index: 1` darüber. Ohne feste Zeilen würde das automatische Platzieren um das Band herum die Zeilen verschieben.
- Die Linie ist ein Kind jeder Spur (`<span class="now">`), mit `left: var(--now)`, über die ganze Höhe und über den Blöcken (`z-index`), auf der heutigen Spur kräftig und mit einem Punkt oben, sonst blass. Die Marke mit der Uhrzeit ist ein Kind der Achse. Alles hängt an `--now` und braucht keine Messung von Positionen, auch nicht nach einer Größenänderung.
- Linie, Marke und Band haben `pointer-events: none` und `aria-hidden="true"`. Die Lücke von 4 px zwischen den Zeilen bleibt frei. Der Marker unterbricht sich dort, das stört nicht.
- Achsenzahlen, die näher als 28 px an der Marke liegen (aus `_trackWidth`), bekommen die Klasse `hide` (`opacity: 0`). 0 und 24 werden genauso behandelt.

### 4. Minutentakt

- `connectedCallback` startet `_scheduleTick()`: ein `setTimeout` auf die nächste volle Minute (`60000 - Date.now() % 60000`, plus 50 ms). Jeder Tick rechnet aus `Date.now()` neu. Ein verspäteter Tick (Tab im Hintergrund, Handy im Standby) springt so auf die richtige Zeit, statt Minuten nachzuholen.
- Ein Tick ruft `_placeNow()`. Hat sich der Wochentag geändert, ruft er stattdessen `_render()`, aber nicht während eines Ziehens: dann merkt er sich den Wechsel, und das Neuzeichnen nach dem Loslassen übernimmt ihn.
- `visibilitychange` auf `document` stößt einen Tick an, sobald die Seite wieder sichtbar ist.
- `disconnectedCallback` löscht Timer und Listener.
- Der Dialog der Karte mit Regler behält die Karte nach dem Schließen (`fritz-thermostat-dial.js`, `_open`), sie bleibt also verbunden. Ein Tick tut nichts, solange die Karte nicht angezeigt wird (`getClientRects()` leer). Beim Öffnen bekommt sie `hass`, rendert und setzt dabei den Marker.

*Alternative:* `setInterval(60000)`. Läuft gegen die volle Minute davon und holt nach dem Aufwachen nichts nach.

### 5. Farben

- Akzentfarbe `--fritz-accent` (`--primary-color`) für Band, Kürzel, Linie und Marke, wie beim Chip *Zeitplan aktiv*. Band: `color-mix(in srgb, var(--fritz-accent) 14%, transparent)` und `box-shadow: inset 3px 0 0 var(--fritz-accent)`.
- Die Linie trägt einen Rand von 1 px in `--card-background-color`, damit sie sich auf den orangen Blöcken abhebt. Die blassen Linien haben `opacity: 0.45` und keinen Rand.
- Mit `prefers-reduced-motion: no-preference` gleitet die Linie mit `transition: left .4s`, sonst springt sie.

### 6. Tests

- `tests/frontend/model.test.mjs`: `weekdayMinute` für Berlin (Montag 00:00, Sonntag 23:59, letzte Märznacht 01:59 → 03:00), für New York (in Berlin schon Dienstag, dort noch Montag) und für UTC.
- Die Karte selbst hat keine DOM-Tests. Geprüft wird sie in `ha-dev` (Aufgabe 3.2).

## Risks / Trade-offs

- **Uhr des Geräts geht falsch** → Der Marker zeigt die falsche Zeit. Die Zeitzone kommt aus Home Assistant, die Uhrzeit vom Gerät. Ein Abgleich mit der Serverzeit wäre zusätzlicher Aufwand für einen seltenen Fall.
- **Ein Timer je Karte** → Bei vielen Karten auf einem Dashboard sind es entsprechend viele Timer pro Minute. Jeder ändert nur eine Variable und einen Text, das fällt nicht ins Gewicht.
- **Akzentfarbe auf Orange** → Blau auf Orange hat wenig Helligkeitskontrast. Der Rand in der Hintergrundfarbe trennt beide; im Mockup in beiden Themes lesbar.

## Migration Plan

Keine Migration. Zurückrollen auf die Vorversion entfernt nur die Anzeige.
