# Tasks

- [x] 1.1 Merker für abgelehnte Zugangsdaten; prüfen: drei Anfragen ergeben eine Anmeldung
- [x] 1.2 `BlockTime` auswerten, Fehler `login_blocked` im Formular; prüfen: keine Anmeldung während der Sperre, danach gelingt die Anfrage; falsches Passwort bleibt ein Anmeldefehler
- [x] 1.3 HTTP 5xx kürzen; prüfen: Test mit 5000 Zeichen
- [x] 1.4 CHANGELOG, `pytest`, `ruff`, `node --test`, `openspec validate fix-login-block --strict`; prüfen: alles grün

## Workflow follow-up

- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
