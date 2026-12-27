# Spec Delta

## ADDED Requirements

### Requirement: Block drücken nach einer Eingabe
Drückt der Nutzer direkt nach dem Tippen einer Temperatur auf einen Block, MUST die Karte die Temperatur senden und danach weiter alle Zustandsänderungen zeigen.

#### Scenario: Temperatur getippt, dann Block gedrückt
- **WHEN** im Feld Komfort 21,5 steht, ohne dass das Feld verlassen wurde, und der Nutzer auf einen Block drückt
- **THEN** wird 21,5 gesendet, und ein späterer Phasenwechsel erscheint in der Karte

### Requirement: Urlaubstemperatur bei unbekannten Zeiträumen
Sind die Zeiträume eines Thermostats unbekannt, MUST die Karte die Temperatur für einen neuen Urlaub freiwillig lassen und darauf hinweisen, dass sonst die zuletzt bekannte gilt.

#### Scenario: Thermostat nicht lesbar
- **WHEN** `periods` leer (`null`) und die Number *Urlaubstemperatur* nicht verfügbar ist
- **THEN** ist das Temperaturfeld kein Pflichtfeld
