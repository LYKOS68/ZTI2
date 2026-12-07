# ZTI2

Deterministischer ZTIS-Regelkern in Go (**Z**ustand, **T**ransformation, **I**nformation, **S**yncpunkt) ohne externe Abhängigkeiten (ausschließlich Go-Standardbibliothek).

Dieses Repository dokumentiert ein monolithisches System, das von `LYKOS68` auf Basis eines durchgängig verfolgten Konzepts über mehrere CLI-KI-Sitzungen mit festen Verhaltens- und Prüfregeln entwickelt wurde. Alle Branches bleiben als historische Arbeitsstände erhalten.

## Entwicklungsgeschichte und Branches

- **`main`:** Monolithische Ein-Datei-Implementierung in `Main.go` — entstanden durch schrittweises Einspeisen und Zusammenführen aller Fragmente in einen einzigen ausführbaren Kern.
- **`ZTI-oldie`:** Zerlegung des Monolithen in eigenständige Go-Programme (`zti/__forcestation/e1_vigil-state` bis `e4_secure-log`, „Monolithen des Monoliths“), Python-Referenzen (`zti/_referenz/`) sowie archivierte Ansätze einer eigenen Programmiersprache (`zti/_alt/`), die nach zunehmender Komplexität beendet wurden.
- **Weitere Branches (`experiment/external-document-gate`, `experiment/external-telemetry-gate`, `zti3/architecture-baseline`):** Dokumentierte Ergebnisse weiterer Experiments- und Architektursitzungen auf Basis des `main`-Kerns.

## Sprachübergreifende Portierbarkeit

Der Inhalt und die Invarianten bleiben bei einer Portierung (z. B. Go → Python oder C/C++ → Python) gleich; es ändern sich nur Schreibweise und Laufzeitmechanik:

- **Semantik:** 2-Bit-Layer (`Objekt`, `Operator`, `Zoom`), `Adresse`/`Opcode`, `inform()`-Gate-Logik (`0`/`1` mit `Grund`) und `3+1`-Prompt-Prüfung (`Luecke`) gegen `kanon.json`.
- **Zustandsmodell:** `State` (`Tick`, `Status`, `Data`), `deltaBinden`/`deltaReset`, Generations-Handles (`Handle{Slot, Gen}`), Capability-Bitset und `O(1)`-Opcode-Dispatch.
- **Schnittstellen:** JSONL-Protokolle (`-lauf`, `-prompt`), CLI-Modi (`-begriff`, `-plan`, `-stress`) und die byte-genauen Referenzdaten in `ref/`.
- **Laufzeitmechanik:** In Go über serielle Schleife (Phase A) bzw. Owner-Goroutine und Channels (Phase B); in Zielsprachen austauschbar (z. B. Queue/Event-Loop in Python).

Unter der MIT-Lizenz steht es jedem frei, den Code zu zerlegen, auf eigene Anwendungen abzuleiten und in beliebige Zielsprachen zu übertragen. Dabei sollte der Zielcode konsequent in Englisch gehalten werden und nur Funktionen enthalten, die einen messbaren und gegen `ref/` prüfbaren Nutzen aufweisen.

## Voraussetzungen

- Go `1.24` oder neuer (verifiziert mit Go `1.24.4`; ausschließlich Standardbibliothek, keine externen Abhängigkeiten).

## Schnellstart

Alle 17 eingebauten Prüfsäulen und Referenzabgleiche gegen `ref/` und `kanon.json` ausführen:

```sh
go run Main.go
```

Weitere CLI-Modi (siehe `Main.go`):

```sh
go run Main.go -begriff "Zustand generieren"
go run Main.go -plan idee-dashboard.jsonl
go run Main.go -lauf -phase a -interval 0.5
go run Main.go -prompt -aus -
go run Main.go -stress 1000
```

## Projektstruktur (`main`)

- `Main.go` — ZTIS-Kern, Zustandsmaschine, Gate, Kanon-Prüfung, Planer, Prompt-Gate und 17 Check-Säulen.
- `kanon.json` — Kanonisches Positions-, Layer-, ID- und Opcode-Modell.
- `profil.json` — Neutrale Zeitbudget-Konfiguration für `-plan` und die Prüfsäule `PLAN-ZEIT`.
- `idee-dashboard.jsonl` — Beispiel-/Aufgaben-DAG für `-plan`.
- `portal-algos.jsonl` — Algorithmus-Katalog mit Referenzquellen.
- `ref/` — Referenz- und Beweis-JSON-Dateien für die automatischen Abgleiche.

## Lizenz und Sicherheit

- **Lizenz:** MIT — siehe [LICENSE](LICENSE).
- **Sicherheit:** Meldungen an die in [SECURITY.md](SECURITY.md) angegebene Adresse (`LYKOS68`).
