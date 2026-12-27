# Spec Delta

## MODIFIED Requirements

### Requirement: Fehlermeldung beim Setzen
Lehnt die Box eine Komfort- oder Eco-Temperatur ab, MUST die Meldung den HTTP-Status und den Fehlertext der Box nennen, gekürzt auf 300 Zeichen und ein Auslassungszeichen.

#### Scenario: Lange Fehlerantwort
- **WHEN** die Box mit HTTP 400 und einem sehr langen Text antwortet
- **THEN** enthält die Meldung den Status 400 und den gekürzten Text, nicht Methode und Pfad der Anfrage
