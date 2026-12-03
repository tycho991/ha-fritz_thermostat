# Design

## Context

Motivation: siehe `proposal.md`.

- Die Box speichert Zeiträume in Jahresminuten. `validate_period` (`holiday.py:160`) begrenzt nur den Beginn auf 365 Tage voraus. Nachgerechnet am 2. Dezember 2026, 12:00: 1.–10. Dezember 2027 besteht die Prüfung, obwohl das Vorkommen 2026 gerade läuft.
- `clear_holidays` (`holiday_services.py:250`) löscht über `starting_on` alle Zeiträume eines Tages; die Karte sendet nur das Datum (`fritz-thermostat-card.js:1122`).
- `_async_change` plant mit allen Zeiträumen der Box, auch mit beendeten, die der `ScheduleCoordinator` erst bei der nächsten Abfrage löscht.
- `without()` vergleicht Zeiträume über die Jahresminuten, nicht über das Jahr.

## Goals / Non-Goals

**Goals:**
- Eine Regel, die genau das beschreibt, was die Box ausführt.
- Die Planer der vier Aktionen möglichst unverändert lassen.

**Non-Goals:**
- Den Aufräumlauf des `ScheduleCoordinator` ändern.
- Eine Auswahl nach Uhrzeit im Aktions-Editor von Home Assistant.

## Decisions

### 1. Vorlauf über das Vorkommen im Vorjahr

`validate_period` prüft statt `start - now > MAX_LEAD_TIME`: Liegt das Ende desselben Zeitraums ein Jahr früher noch nicht in der Vergangenheit, wird abgelehnt. Berechnet mit den vorhandenen Funktionen: `from_year_minutes(year_minutes(end, tz), end.year - 1, tz) > now`, mit `tz` aus `end`. Die Regel schließt die bisherige ein, weil der Beginn vor dem Ende liegt; `MAX_LEAD_TIME` entfällt. Sie greift auch, wenn das Vorjahres-Vorkommen erst noch kommt (z. B. am 29. November 2026 für den 1.–3. Dezember 2027).

Laufende Zeiträume (`start_absence`) trifft sie nicht: Ihr Beginn liegt nicht in der Zukunft und die Dauer unter einem Jahr.

Der Schlüssel `holiday_too_far` bleibt. Platzhalter und Text nennen nun das Ende statt des Beginns: „Der Urlaub endet mehr als ein Jahr in der Zukunft ({end}). Die Fritzbox speichert Urlaube ohne Jahreszahl und würde ihn schon vorher ausführen.“

### 2. `clear_holidays` mit genauem Beginn

Das Schema nutzt `_moment` wie bei `end`: Ein Datum bleibt ein Datum, eine Angabe mit Uhrzeit wird zu `datetime`. `starting_at(periods, moment)` vergleicht die Ortszeit auf die Minute im selben Jahr, ohne `fold`: Die Box kennt die doppelte Stunde der Zeitumstellung nicht. Ein Beginn kann je Thermostat nur einmal vorkommen (Überschneidungsregel), ein zusätzliches Ende ist nicht nötig.

Der Selektor in `services.yaml` bleibt `date`; die Beschreibung erwähnt die Angabe mit Uhrzeit. Die Meldung `holiday_no_period_on` nennt bei einer Uhrzeit Datum und Uhrzeit.

*Alternativen:*
- In der Bestätigung alle betroffenen Zeiträume nennen: Der Nutzer könnte den einzelnen weiterhin nicht löschen.
- Neues Feld `start_time`: zwei Felder für dieselbe Angabe.

### 3. Karte

*Entfernen* sendet `model.serviceTime({date, hour})` des Beginns in der Zeitzone von Home Assistant, wie beim Anlegen. Verknüpfte Räume bleiben wie bisher: alle mit einem Zeitraum desselben Beginns.

### 4. Beendete Zeiträume aus dem Ergebnis entfernen

`_async_change` filtert nach dem Planer: `change.periods` ohne Zeiträume mit `has_ended(now)`, erst danach `validate_periods`. Gefiltert wird über `has_ended`, nicht über `without()`, weil ein neuer Zeitraum dieselben Jahresminuten wie ein beendeter haben kann.

Die Planer sehen weiter die volle Liste. Damit löscht `clear_holidays` auch beendete Zeiträume, und `end_absence` schreibt ohne laufenden Zeitraum nichts.

*Alternative:* schon die Eingabe filtern. `clear_holidays` fände dann einen beendeten, in der Karte noch sichtbaren Zeitraum nicht und meldete einen Fehler.

## Risks / Trade-offs

- **Fehlerhaft angelegte Zeiträume aus alten Versionen bleiben auf der Box** → CHANGELOG nennt, wie man sie erkennt (*Urlaub aktiv* an, obwohl der Zeitraum erst im nächsten Jahr beginnt) und mit `clear_holidays` löscht.
- **Neue Karte mit alter Integration** (Cache): `clear_holidays` mit Uhrzeit würde abgelehnt → nur bis zum Neustart nach dem Update; die Karte zeigt die Meldung, es wird nichts gelöscht.

## Migration Plan

Keine Migration. Zurückrollen: gespeicherte Zeiträume bleiben gültig.
