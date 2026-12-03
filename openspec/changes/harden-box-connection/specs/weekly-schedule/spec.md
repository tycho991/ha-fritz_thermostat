# Spec Delta

## MODIFIED Requirements

### Requirement: Aktualität der Zeitplan-Daten
Die Integration MUST die Zeitplan-Daten aller Heizkörperregler regelmäßig, spätestens alle 10 Minuten, und unmittelbar nach jedem erfolgreichen Schreiben neu von der Box laden. Ist die Box vorübergehend nicht erreichbar, MUST der letzte bekannte Stand bis zu 25 Minuten nach dem letzten erfolgreichen Lesen erhalten bleiben.

#### Scenario: Neuladen nach dem Schreiben
- **WHEN** `set_schedule` erfolgreich war
- **THEN** spiegeln die in Home Assistant gehaltenen Zeitplan-Daten (z. B. in den Diagnosedaten) sofort den neuen Plan wider

#### Scenario: Box kurz nicht erreichbar
- **WHEN** eine regelmäßige Abfrage wegen eines Verbindungsfehlers scheitert
- **THEN** bleiben die zuletzt geladenen Zeitplan-Daten erhalten

#### Scenario: Diagnosedaten enthalten den Timer
- **WHEN** die Diagnosedaten der Integration heruntergeladen werden
- **THEN** enthalten sie je Heizkörperregler das `timer`-Objekt, Zugangsdaten bleiben geschwärzt
