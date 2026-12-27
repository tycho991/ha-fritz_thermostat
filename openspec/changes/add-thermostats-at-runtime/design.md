# Design

## Decisions

1. **Ein gemeinsamer Helfer** `async_add_thermostat_entities` hört auf den Coordinator der Übersicht und merkt sich je Plattform die bekannten UIDs.
2. **Zeitplan und Geräte nur bei neuen UIDs nachladen,** sonst bliebe der Rhythmus von 10 Minuten nicht erhalten.
