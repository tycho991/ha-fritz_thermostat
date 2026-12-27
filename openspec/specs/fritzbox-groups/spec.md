# fritzbox-groups Specification

## Purpose

Legt fest, wie die Integration mit Thermostatgruppen der Fritzbox umgeht: Gruppen erscheinen nicht als Geräte in Home Assistant, Regler in einer Gruppe bleiben normale Geräte und zeigen an, zu welcher Gruppe sie gehören.

## Requirements

### Requirement: Gruppen werden nicht als Geräte angelegt
Die Integration MUST nur Heizkörperregler als Geräte mit Entitäten anlegen. Eine Thermostatgruppe der Fritzbox MUST weder ein Gerät noch Entitäten (Komfort, Eco, Zeitplan-Sensor, Schalter) erhalten.

#### Scenario: Box mit Gruppen
- **WHEN** die Box zwei Regler „Wohnzimmer links“ und „Wohnzimmer rechts“ und eine Gruppe „Wohnzimmer“ mit beiden als Mitglieder meldet
- **THEN** legt die Integration genau zwei Geräte an, „Wohnzimmer links“ und „Wohnzimmer rechts“, jeweils mit ihren Entitäten, und keines für „Wohnzimmer“

#### Scenario: Einrichtung nur mit Gruppen-Zugang
- **WHEN** die Box beim Einrichten Regler und Gruppen meldet
- **THEN** gelingt die Einrichtung, und die Gruppen tauchen in keiner Liste von Geräten der Integration auf

### Requirement: Alte Gruppen-Geräte werden entfernt
Hat eine frühere Version der Integration Geräte für Gruppen angelegt, die die Box weiter als Gruppe meldet, MUST die Integration diese Geräte samt ihren Entitäten beim Einrichten aus Home Assistant entfernen. Geräte von Reglern, die die Box weiter meldet, MUST dabei erhalten bleiben. Gruppen, die auf der Box schon gelöscht sind, fallen unter die Anforderung zu nicht mehr gemeldeten Geräten.

#### Scenario: Update von einer Version mit Gruppen-Geräten
- **WHEN** Home Assistant ein Gerät der Integration für die Gruppe „Wohnzimmer“ kennt, die Box diese Gruppe weiter meldet und die Integration nach dem Update eingerichtet wird
- **THEN** ist das Gerät „Wohnzimmer“ mit seinen Entitäten entfernt, die Geräte der beiden Regler und ihre Entitäten bestehen weiter

#### Scenario: Gruppe auf der Box gelöscht
- **WHEN** Home Assistant ein Gerät der Integration für eine Gruppe kennt, die die Box nicht mehr meldet
- **THEN** bleibt das Gerät nicht verfügbar stehen und lässt sich über *Gerät löschen* entfernen

#### Scenario: Gruppe mit abweichender AIN
- **WHEN** die Box eine Gruppe meldet, deren AIN von ihrer UID abweicht, und ein Gerät mit dieser AIN aus einer früheren Version besteht
- **THEN** wird das Gerät beim Einrichten entfernt

### Requirement: Nicht mehr gemeldete Geräte lassen sich löschen
Meldet die Box einen Regler nicht mehr, MUST sich sein Gerät in Home Assistant über *Gerät löschen* entfernen lassen. Für einen Regler, den die Box weiter meldet, MUST das Löschen abgelehnt werden.

#### Scenario: Regler auf der Box gelöscht
- **WHEN** ein Regler von der Box entfernt wurde und der Nutzer sein Gerät in Home Assistant löscht
- **THEN** wird das Gerät entfernt

#### Scenario: Regler noch vorhanden
- **WHEN** der Nutzer das Gerät eines Reglers löschen will, den die Box weiter meldet
- **THEN** lehnt Home Assistant das Löschen ab, und das Gerät bleibt

### Requirement: Regler in einer Gruppe bleiben eigenständig
Ein Regler, der auf der Fritzbox Mitglied einer Gruppe ist, MUST wie ein Regler ohne Gruppe behandelt werden: eigene Entitäten, und Aktionen sowie der Schalter *Zeitplan aktiv* MUST nur den Timer dieses Reglers lesen und schreiben, nicht den der Gruppe oder anderer Mitglieder.

#### Scenario: Plan für einen Regler in einer Gruppe setzen
- **WHEN** `set_schedule` für „Wohnzimmer links“ aufgerufen wird, der in der Gruppe „Wohnzimmer“ steckt
- **THEN** ändert sich nur der Timer von „Wohnzimmer links“, die Timer der Gruppe und von „Wohnzimmer rechts“ bleiben unverändert

### Requirement: Gruppe als Attribut des Zeitplan-Sensors
Ist ein Regler Mitglied einer Gruppe, MUST sein Sensor *Zeitplan* den Namen der Gruppe im Attribut `fritzbox_group` zeigen. Ohne Gruppe MUST das Attribut leer sein.

#### Scenario: Regler in einer Gruppe
- **WHEN** der Regler „Wohnzimmer links“ Mitglied der Gruppe „Wohnzimmer“ ist
- **THEN** hat sein Sensor *Zeitplan* das Attribut `fritzbox_group` mit dem Wert „Wohnzimmer“

#### Scenario: Regler ohne Gruppe
- **WHEN** ein Regler keiner Gruppe angehört
- **THEN** ist das Attribut `fritzbox_group` seines Sensors *Zeitplan* leer

### Requirement: Nicht geladene Integration
Ist der Config-Entry nicht geladen, MUST die Integration das Löschen eines Geräts ablehnen und in den Diagnosedaten den geschwärzten Eintrag liefern.

#### Scenario: Box beim Start nicht erreichbar
- **WHEN** der Nutzer in diesem Zustand Diagnosedaten lädt oder ein Gerät löscht
- **THEN** erhält er die Daten des Eintrags ohne Zugangsdaten, und das Gerät bleibt
