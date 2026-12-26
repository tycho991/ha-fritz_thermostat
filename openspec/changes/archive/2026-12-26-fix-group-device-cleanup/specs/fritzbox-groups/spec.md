# Spec Delta

## MODIFIED Requirements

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
