# Spec Delta

## ADDED Requirements

### Requirement: Ziehen bei geändertem Plan
Steht der gezogene Block beim Loslassen nicht mehr unverändert an seiner Stelle im Plan, MUST die Karte das Ziehen verwerfen, ohne einen Block zu ändern. Verschwindet der Block während des Ziehens, MUST die Karte danach weiter alle Zustandsänderungen zeigen.

#### Scenario: Neuer Plan während des Ziehens
- **WHEN** ein Block gezogen wird und inzwischen ein Plan ankommt, der an dieser Stelle keinen oder einen anderen Block hat
- **THEN** zeigt die Karte nach dem Loslassen den neuen Plan ohne ungespeicherte Änderungen

#### Scenario: Löschen während des Ziehens
- **WHEN** der gezogene Block per Taste gelöscht wird
- **THEN** erscheint ein späterer Phasenwechsel in der Karte

### Requirement: Texte nach einem Verbindungsfehler
Lassen sich die übersetzten Fehlertexte nicht laden, MUST die Karte es ohne Neuladen der Seite erneut versuchen.

#### Scenario: Ein Fehler beim Laden
- **WHEN** das erste Laden scheitert und ein späteres gelingt
- **THEN** zeigt die Regelprüfung übersetzte Sätze
