# Proposal

## Why

War die Integration nicht geladen, brachen *Gerät löschen* und der Download der Diagnosedaten mit einem unerwarteten Fehler ab. Eine Zeitüberschreitung bei der Anmeldung ergab eine Meldung ohne Grund.

## What Changes

- Ohne geladenen Config-Entry wird das Löschen abgelehnt, die Diagnosedaten enthalten nur den geschwärzten Eintrag.
- Die Zeitüberschreitung nennt ihren Grund.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `fritzbox-groups`: Löschen bei nicht geladener Integration.
- `box-connection`: Grund in der Meldung.

## Impact

- **Code:** `__init__.py`, `diagnostics.py`, `api.py`.
