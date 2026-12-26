# Proposal

## Why

Ein nach der Einrichtung gekoppelter Heizkörperregler bekam erst nach einem Neuladen der Integration Gerät und Entitäten. Antwortete die Box beim Start zuerst mit einer leeren Liste, blieb die Integration ganz ohne Entitäten.

## What Changes

- Neue Regler bekommen mit der nächsten Abfrage der Übersicht Gerät und Entitäten; Zeitplan und Geräteangaben werden sofort geladen.

Bewusst **nicht** in diesem Change: Ein Regler, dessen Gerät im laufenden Betrieb gelöscht und der danach wieder gekoppelt wird, erscheint erst nach dem Neuladen.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `device-info`: Regler, die später dazukommen.

## Impact

- **Code:** `entity.py`, `__init__.py`, alle vier Plattformen.
- **Tests:** `test_new_thermostats.py`.
