# box-connection Specification

## Purpose

Legt fest, wie die Integration mit der Sitzung auf der Fritzbox, mit unlesbaren Antworten und mit Ausfällen umgeht, damit kurze Störungen nicht auffallen und lange nicht verborgen bleiben.

## Requirements

### Requirement: Abgelaufene Sitzung
Läuft die Sitzung auf der Box ab, MUST die Integration sich einmal neu anmelden und die betroffenen Anfragen wiederholen, auch wenn mehrere Abfragen oder Aktionen gleichzeitig anstehen. Nach neuen Zugangsdaten MUST sie nur fragen, wenn die Box die Anmeldung selbst oder die Anfrage nach einer neuen Anmeldung ablehnt.

#### Scenario: Zwei Abfragen nach Ablauf der Sitzung
- **WHEN** die Sitzung abgelaufen ist und die Abfragen der Übersicht und einer Unit-Konfiguration gleichzeitig anstehen
- **THEN** meldet sich die Integration genau einmal neu an, beide Abfragen gelingen, und es startet keine erneute Anmeldung durch den Nutzer

#### Scenario: Rechte fehlen wirklich
- **WHEN** die Box eine Anfrage auch nach der neuen Anmeldung mit HTTP 401, 403 oder 400 mit Code 3001 ablehnt
- **THEN** meldet die Integration fehlende Rechte

### Requirement: Unlesbare Antworten
Eine Antwort der Box mit Erfolgsstatus, die sich nicht auswerten lässt, MUST die Integration wie einen Verbindungsfehler behandeln. Das gilt auch für eine unlesbare Login-Challenge. Sie MUST weder die Daten anderer Thermostate verwerfen noch eine Aktion ohne verständliche Meldung abbrechen.

#### Scenario: HTML statt JSON bei einem Thermostat
- **WHEN** die Box auf die Konfiguration eines von zwei Thermostaten mit HTTP 200 und einer HTML-Seite antwortet
- **THEN** behält dieses Thermostat seinen letzten Stand, das andere zeigt die neuen Daten

#### Scenario: Leere Konfiguration
- **WHEN** die Box auf die Konfiguration eines Thermostats mit HTTP 200 und leerem Inhalt antwortet
- **THEN** behält dieses Thermostat seinen letzten Stand

#### Scenario: Aktion mit unlesbarer Antwort
- **WHEN** `set_schedule` zwei Ziele hat und die Box beim ersten mit einer HTML-Seite antwortet
- **THEN** wird das zweite geschrieben, und die Meldung nennt das erste Thermostat

#### Scenario: Kaputte Challenge bei der Einrichtung
- **WHEN** die Box bei der Einrichtung eine unvollständige Login-Challenge liefert
- **THEN** meldet das Formular, dass die Verbindung nicht möglich ist

### Requirement: Kurze Ausfälle
Scheitert eine Abfrage mit einem Verbindungsfehler, MUST die Integration den letzten Stand weiter zeigen: Komfort-, Eco-Temperatur und *Urlaub aktiv* bis 10 Minuten, Zeitplan, Zeitplan-Schalter und Urlaubstemperatur bis 25 Minuten nach dem letzten erfolgreichen Lesen.

#### Scenario: Neustart der Box
- **WHEN** die Box 5 Minuten lang nicht antwortet
- **THEN** behalten alle Entitäten ihre Werte und bleiben verfügbar

### Requirement: Lange Ausfälle
Nach Ablauf der Frist MUST die nächste gescheiterte Abfrage die betroffenen Entitäten nicht verfügbar machen, beim Zeitplan je Thermostat. Antwortet die Box wieder, MUST die nächste Abfrage sie wieder verfügbar machen.

#### Scenario: Box ausgeschaltet
- **WHEN** die Box länger als 10 Minuten nicht antwortet
- **THEN** sind Komfort-, Eco-Temperatur und *Urlaub aktiv* nicht verfügbar

#### Scenario: Ein Thermostat lange nicht lesbar
- **WHEN** die Konfiguration eines von zwei Thermostaten länger als 25 Minuten nicht lesbar ist
- **THEN** sind dessen Zeitplan-Entitäten nicht verfügbar, die des anderen bleiben verfügbar

#### Scenario: Box ist zurück
- **WHEN** die Box nach einem langen Ausfall wieder antwortet
- **THEN** zeigen die Entitäten nach der nächsten Abfrage die aktuellen Werte

### Requirement: Ausfälle im Log
Ein Ausfall MUST einmal als Warnung protokolliert werden, nicht bei jeder gescheiterten Abfrage. Sein Ende MUST protokolliert werden.

#### Scenario: Mehrere gescheiterte Abfragen
- **WHEN** fünf Abfragen der Übersicht nacheinander scheitern und die sechste gelingt
- **THEN** enthält das Log genau eine Warnung zum Beginn und eine Meldung zum Ende des Ausfalls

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

### Requirement: Meldung bei abgelehnten Zugangsdaten
Scheitert das Schreiben, weil die Box Benutzername oder Passwort ablehnt, MUST die Meldung zur erneuten Anmeldung auffordern und nicht ein fehlendes Recht nennen. Fehlende Rechte MUST sie nur nennen, wenn alle Fehler des Aufrufs Rechte betreffen.

#### Scenario: Passwort geändert
- **WHEN** nach einer Passwortänderung ein Plan gespeichert wird
- **THEN** sagt die Meldung, dass die Anmeldung abgelehnt wurde

#### Scenario: Gemischte Fehler
- **WHEN** ein Ziel an fehlenden Rechten und ein anderes an einer Zeitüberschreitung scheitert
- **THEN** nennt die Meldung beide mit ihrem Fehler

### Requirement: Grund bei Zeitüberschreitung der Anmeldung
Antwortet die Box bei der Anmeldung nicht rechtzeitig, MUST die Meldung das nennen.

#### Scenario: Keine Antwort
- **WHEN** die Anmeldung in eine Zeitüberschreitung läuft
- **THEN** steht in Log und Meldung, dass keine Antwort kam
