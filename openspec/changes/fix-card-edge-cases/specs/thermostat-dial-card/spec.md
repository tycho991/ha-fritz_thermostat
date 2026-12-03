# Spec Delta

## ADDED Requirements

### Requirement: Verlassen der Ansicht mit offenem Dialog
Verlässt der Nutzer die Ansicht, während der Dialog offen ist, MUST die Karte den Dialog schließen. Nach der Rückkehr MUST das Kalender-Symbol ihn wieder öffnen. Ungespeicherte Änderungen MUST dabei wie beim normalen Schließen erhalten bleiben.

#### Scenario: Zurück-Taste
- **WHEN** der Dialog offen ist, der Nutzer mit der Zurück-Taste zu einer anderen Ansicht wechselt und wieder zurückkehrt
- **THEN** ist der Dialog geschlossen, und ein Tipp auf das Kalender-Symbol öffnet ihn über dem Dashboard

#### Scenario: Ungespeicherte Änderungen
- **WHEN** im Dialog ein Block verschoben, die Ansicht verlassen und wieder geöffnet wird, ohne die Seite neu zu laden
- **THEN** markiert das Symbol die ungespeicherten Änderungen, und der Dialog zeigt den verschobenen Block
