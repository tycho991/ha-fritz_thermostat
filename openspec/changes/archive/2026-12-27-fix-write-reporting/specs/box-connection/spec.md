# Spec Delta

## ADDED Requirements

### Requirement: Meldung bei abgelehnten Zugangsdaten
Scheitert das Schreiben, weil die Box Benutzername oder Passwort ablehnt, MUST die Meldung zur erneuten Anmeldung auffordern und nicht ein fehlendes Recht nennen. Fehlende Rechte MUST sie nur nennen, wenn alle Fehler des Aufrufs Rechte betreffen.

#### Scenario: Passwort geändert
- **WHEN** nach einer Passwortänderung ein Plan gespeichert wird
- **THEN** sagt die Meldung, dass die Anmeldung abgelehnt wurde

#### Scenario: Gemischte Fehler
- **WHEN** ein Ziel an fehlenden Rechten und ein anderes an einer Zeitüberschreitung scheitert
- **THEN** nennt die Meldung beide mit ihrem Fehler
