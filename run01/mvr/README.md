# ZTI-S Minimal Viable Reproduction (Goldene Form)

Die konsolidierte, minimalisierte Kernimplementierung der ZTI-S Engine nach [LOCK_ORDER.md](../01_spezifikationen/LOCK_ORDER.md) und [ZTI-KONZEPT.md](../01_spezifikationen/ZTI-KONZEPT.md).

## Komponenten

| Datei | Sprache | Verantwortung |
|---|---|---|
| `zti.ps1` | PowerShell 7+ | Autarke ZTI-S Engine mit I/O Shield, Anti-Always-Pass Gate, State Machine, Idempotenz & Test-Suite |
| `main.cpp` | C++17 | Hochperformante native C++ Variante mit OpenSSL SHA-256 und POSIX fsync |
| `build.sh` | Bash | Kompilierungs- und Test-Skript für die C++-Variante |

## Verwendung

### PowerShell
```powershell
# 1. Vollständiger Selbsttest (6/6 Prüfungen)
pwsh -NoProfile -File mvr/zti.ps1 -Action Test

# 2. Einen ZTI-Zyklus ausführen (Z0 -> T -> I -> S -> Delta -> Z1)
pwsh -NoProfile -File mvr/zti.ps1 -Action Step -LibraryPath ./bibliothek.txt -InputFact "Neuer Fakt" -Demand "KONTEXT"

# 3. Zustand der Bibliothek inspizieren
pwsh -NoProfile -File mvr/zti.ps1 -Action Inspect -LibraryPath ./bibliothek.txt
```

### C++
```bash
# Kompilieren und Testsuite ausführen
bash mvr/build.sh

# Schritt ausführen
/tmp/zti_cpp step ./bibliothek.txt "Neuer Fakt" "KONTEXT"

# Inspektion
/tmp/zti_cpp inspect ./bibliothek.txt
```

## Garantierte Invarianten
1. **Atomare I/O (B1/B3):** Dateien werden über `.tmp` mit explizitem Flush und atomarem Rename geschrieben. Fehler beim Lesen führen nie zu stillem Datenverlust.
2. **Anti-Always-Pass (Bravo):** Leereingaben, Überlängen und Blocklisten-Begriffe werden hart abgewiesen (Gate Bit 0).
3. **Störfall-Heilung (Charlie):** Korrupte Dateien (z.B. ungültiges UTF-8) werden als STOERFALL erkannt; der Zustand heilt zu `CLEAN`, die Datei bleibt unverändert.
4. **Idempotenz (ZUSATZ):** Wiederholte Eingaben erzeugen keinen doppelten Eintrag und verändern die Prüfsumme nicht (`LEERLAUF`).
5. **Konditionale Schließung:** $Z_0 \to T \to I \to S \to \Delta \to Z_1$ wird strikt eingehalten und verifiziert.
