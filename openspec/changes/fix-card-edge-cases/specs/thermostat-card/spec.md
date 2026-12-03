# Spec Delta

## ADDED Requirements

### Requirement: Gespeicherter Plan trifft ein
Nach erfolgreichem Speichern MUST die Karte die Leiste *Speichern*/*Verwerfen* entfernen, sobald der Sensor den gespeicherten Plan zeigt. Pläne MUST dabei als gleich gelten, wenn sie dieselben Komfort-Zeiträume ergeben. Andere Änderungen am Sensor, etwa ein Phasenwechsel oder ein nicht verfügbarer Zustand, MUST nicht als eingetroffener Plan gelten.

#### Scenario: Berührende Blöcke
- **WHEN** der gespeicherte Plan 08:00–18:00 enthält, der Nutzer daraus 08:00–12:00 und 12:00–18:00 macht und speichert
- **THEN** zeigt die Karte nach dem Speichern 08:00–18:00 ohne ausstehende Änderungen

#### Scenario: Phasenwechsel nach dem Speichern
- **WHEN** der Plan gespeichert ist, der neue Plan noch nicht eingetroffen ist und der Sensor nur die Phase wechselt
- **THEN** behält die Karte den bearbeiteten Plan

### Requirement: Änderungen nach dem Speichern
Ändert der Nutzer den Plan nach dem Speichern, bevor der gespeicherte Plan eintrifft, MUST die Karte diese Änderungen behalten. Der eingetroffene Plan MUST dabei als neuer Ausgangsstand gelten, ohne Hinweis auf eine Änderung von außen.

#### Scenario: Weiter bearbeiten
- **WHEN** der Montag gespeichert wurde, der Nutzer gleich danach den Dienstag ändert und dann der gespeicherte Plan eintrifft
- **THEN** zeigt das Raster weiter den geänderten Dienstag, *Speichern* und *Verwerfen* sind verfügbar, und kein Hinweis auf eine Änderung von außen erscheint
