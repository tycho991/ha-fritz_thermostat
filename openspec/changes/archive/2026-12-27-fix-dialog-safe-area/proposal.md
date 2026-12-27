# Proposal

## Why

In der Android-App lag der Kopf des Wochenplan-Dialogs unter der Statusleiste: Titel und Schließen-Knopf waren kaum lesbar und schwer zu treffen. Der Dialog füllt auf dem Handy den ganzen Bildschirm, ließ aber die verdeckten Ränder nicht frei.

## What Changes

- Der Dialog hält die Ränder frei, die Home Assistant als verdeckt meldet (`--safe-area-inset-*`), oben, unten und seitlich.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `thermostat-dial-card`: Dialog und verdeckte Bildschirmränder.

## Impact

- **Code:** `frontend/fritz-thermostat-dial.js`.
