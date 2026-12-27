# Spec Delta

## ADDED Requirements

### Requirement: Zahlenformat im Urlaubshinweis
Der Hinweis zur Urlaubstemperatur MUST die Temperatur mit dem Dezimalzeichen der Sprache des Nutzers zeigen.

#### Scenario: Deutsche Oberfläche
- **WHEN** 16 °C bekannt sind und die Sprache Deutsch ist
- **THEN** nennt der Hinweis „16,0 °C“
