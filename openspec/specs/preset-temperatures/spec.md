# preset-temperatures Specification

## Purpose

Legt fest, wie sich die Entitäten für Komfort- und Eco-Temperatur eines Heizkörperreglers verhalten, nachdem der Nutzer oder eine Karte sie gesetzt hat.

## Requirements

### Requirement: Aktualität nach dem Setzen
Nach erfolgreichem Setzen der Komfort- oder Eco-Temperatur MUST die Integration den Stand der Box lesen, bevor der Aufruf zurückkehrt, sodass die Entität danach den neuen Wert zeigt. Das MUST auch für mehrere Änderungen kurz nacheinander gelten.

#### Scenario: Komfort und Eco nacheinander
- **WHEN** die Komfort-Temperatur auf 21 °C und zwei Sekunden später die Eco-Temperatur auf 17 °C gesetzt wird
- **THEN** zeigt die Eco-Entität 17 °C, sobald der zweite Aufruf zurückkehrt

#### Scenario: Mehrere Regler zugleich
- **WHEN** die Komfort-Temperatur zweier Regler mit einem Aufruf auf 21 °C gesetzt wird
- **THEN** zeigen beide Entitäten 21 °C, sobald der Aufruf zurückkehrt

### Requirement: Fehlermeldung beim Setzen
Lehnt die Box eine Komfort- oder Eco-Temperatur ab, MUST die Meldung den HTTP-Status und den Fehlertext der Box nennen, gekürzt auf 300 Zeichen und ein Auslassungszeichen.

#### Scenario: Lange Fehlerantwort
- **WHEN** die Box mit HTTP 400 und einem sehr langen Text antwortet
- **THEN** enthält die Meldung den Status 400 und den gekürzten Text, nicht Methode und Pfad der Anfrage

### Requirement: Schrittweite
Die Integration MUST eine gesetzte Komfort- oder Eco-Temperatur auf 0,5 °C runden, bevor sie sie sendet.

#### Scenario: Wert zwischen den Schritten
- **WHEN** die Komfort-Temperatur auf 21,3 gesetzt wird
- **THEN** erhält die Box 21,5
