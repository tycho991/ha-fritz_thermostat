# Spec Delta

## ADDED Requirements

### Requirement: Abgelehnte Zugangsdaten
Hat die Box die Zugangsdaten abgelehnt, MUST die Integration sie nicht erneut senden, bis der Nutzer neue eingegeben hat oder die Integration neu geladen wurde.

#### Scenario: Passwort auf der Box geändert
- **WHEN** das Passwort geändert wurde und danach Übersicht, Zeitpläne mehrerer Thermostate und Geräte abgefragt werden
- **THEN** sendet die Integration genau eine Anmeldung und fordert den Nutzer zur erneuten Anmeldung auf

### Requirement: Anmeldesperre der Box
Meldet die Box vor der Anmeldung eine Sperre, MUST die Integration keine Anmeldung versuchen und den Fall wie einen Verbindungsfehler behandeln, nicht wie falsche Zugangsdaten. Bei Einrichtung und erneuter Anmeldung MUST das Formular die Sperre nennen.

#### Scenario: Sperre durch ein anderes Gerät
- **WHEN** die Sitzung abläuft, während die Box Anmeldungen sperrt
- **THEN** bleiben die Werte wie bei einem kurzen Ausfall erhalten, und nach dem Ende der Sperre meldet sich die Integration ohne Zutun des Nutzers an

#### Scenario: Falsches Passwort
- **WHEN** die Box keine Sperre meldet und die Anmeldung ablehnt
- **THEN** gelten die Zugangsdaten als falsch

### Requirement: Kurze Fehlertexte
Meldungen zu HTTP-Fehlern der Box MUST Status und Fehlertext nennen, den Fehlertext gekürzt auf 300 Zeichen und ein Auslassungszeichen.

#### Scenario: Serverfehler mit langer Seite
- **WHEN** die Box ein Schreiben mit HTTP 500 und einer langen HTML-Seite beantwortet
- **THEN** enthält die Meldung den Status 500 und nur den Anfang der Seite
