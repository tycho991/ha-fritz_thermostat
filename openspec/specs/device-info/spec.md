# device-info Specification

## Purpose

Legt fest, welche Angaben zu Hersteller, Modell und Firmware die Geräteseite eines Heizkörperreglers zeigt, woher sie kommen und dass sie andere Funktionen nicht bremsen.

## Requirements

### Requirement: Angaben auf der Geräteseite
Die Integration MUST am Gerät jedes Heizkörperreglers Hersteller, Modell, Modell-Kennung und Firmware so zeigen, wie die Box sie meldet. Angaben, die die Box nicht meldet, MUST sie unverändert lassen.

#### Scenario: Regler mit allen Angaben
- **WHEN** die Box für einen Regler Produktname „FRITZ!Smart Thermo 301“, Kennung `0x60007` und Firmware `05.34` meldet
- **THEN** zeigt die Geräteseite genau diese Angaben

#### Scenario: Firmware-Update
- **WHEN** die Box nach einem Update eine neue Firmware meldet
- **THEN** zeigt die Geräteseite sie spätestens 10 Minuten später

### Requirement: Hersteller
Der von der Box gemeldete Hersteller MUST über Neustarts und Neuladen der Integration erhalten bleiben. „AVM“ MUST nur erscheinen, wenn für das Gerät noch kein Hersteller bekannt ist.

#### Scenario: Anderer Hersteller
- **WHEN** die Box für einen Regler den Hersteller „FRITZ!“ meldet und die Integration neu geladen wird, während die Geräteübersicht nicht lesbar ist
- **THEN** steht am Gerät weiter „FRITZ!“

#### Scenario: Noch nichts bekannt
- **WHEN** ein Regler neu angelegt wird und die Geräteübersicht nicht lesbar ist
- **THEN** steht am Gerät „AVM“

### Requirement: Keine Auswirkung auf andere Funktionen
Das Lesen der Geräteübersicht MUST unabhängig vom Lesen des Zeitplans sein und MUST nicht Teil des Neuladens nach einer Aktion oder einem Schaltvorgang sein. Scheitert es, MUST der letzte Stand bleiben, ohne Warnung im Log, und alle Entitäten MUST verfügbar bleiben.

#### Scenario: Schreiben liest die Geräte nicht
- **WHEN** `set_schedule`, der Schalter *Zeitplan aktiv*, eine Urlaubsaktion oder die Urlaubstemperatur erfolgreich schreibt
- **THEN** fragt die Integration die Geräteübersicht deshalb nicht ab

#### Scenario: Geräteübersicht nicht lesbar
- **WHEN** die Box die Geräteübersicht mit einem Fehler beantwortet, alles andere aber liefert
- **THEN** bleiben alle Entitäten verfügbar und die Angaben am Gerät unverändert

### Requirement: Später gemeldete Regler
Meldet die Box nach der Einrichtung einen weiteren Heizkörperregler, MUST die Integration mit der nächsten Abfrage der Übersicht sein Gerät mit allen Entitäten anlegen und Zeitplan und Geräteangaben sofort laden, ohne dass der Nutzer sie neu lädt.

#### Scenario: Neuer Regler
- **WHEN** ein weiterer Regler an der Box angemeldet wird, während Home Assistant läuft
- **THEN** hat er nach der nächsten Abfrage ein Gerät mit allen Entitäten

#### Scenario: Gelöscht und wieder gekoppelt
- **WHEN** ein Regler von der Box entfernt, sein Gerät in Home Assistant gelöscht und er später wieder angemeldet wird
- **THEN** hat er nach der nächsten Abfrage wieder ein Gerät mit allen Entitäten

#### Scenario: Leere Liste beim Start
- **WHEN** die Box beim Start von Home Assistant keine Regler meldet und kurz darauf alle
- **THEN** erhalten alle ihre Entitäten ohne Neuladen
