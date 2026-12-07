# Mitwirken (Contributing)

## Technische Leitplanken

- **Nur Go-Standardbibliothek:** `Main.go` nutzt keine externen Pakete. Neue Abhängigkeiten erfordern eine ausdrückliche Begründung.
- **Kanon- und Referenztreue:** Änderungen am Kern dürfen bestehende Check-Säulen und die Referenzdaten in `kanon.json` und `ref/` nicht brechen.
- **Keine sensiblen Daten:** Keine `.env`-Dateien, Schlüssel, Tokens, Zugangsdaten, personenbezogenen Daten oder lokalen Absolutpfade committen (siehe `.gitignore`).

## Prüfung vor einem Beitrag

```sh
go run Main.go
go vet Main.go
```

Alle 17 Prüfsäulen müssen ohne Abweichung (`BESTANDEN`, Exit-Code `0`) durchlaufen.
