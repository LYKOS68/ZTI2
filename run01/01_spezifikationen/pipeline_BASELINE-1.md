# pipeline.py — PIPELINE BASELINE-1 (eingefroren 2026-08-29)

Arbeitsvertrag: `01_spezifikationen/ENTWICKLUNGSVERTRAG.md` · Zugriffsordnung:
`01_spezifikationen/LOCK_ORDER.md`.

**Status:** eingefroren. Nichts ändern, bis ein konkreter Auslöser eine der drei
Erweiterungen rechtfertigt.

## Was es ist
`pipeline.py` — eine ausführbare ZTIS-Instanz auf Pipeline-Zoomstufe.
Die Namen Z, T, I und S sind Rollen am selben Ablauf, keine zusätzlichen Module:

- **Z / Zustand:** Eingabe-, Ausgabe- und Logdatei vor und nach dem Lauf.
- **T / Transformation:** lesen, normalisieren, atomar schreiben und hashen.
- **I / Information:** Text, Ergebnis, Hash und letzter protokollierter Hash.
- **S / Syncpunkt:** Vergleich, Skip oder Export sowie die Reaktion auf ein beschädigtes Log.

Der Syncpunkt bindet den neuen Zustand. „Integration“ und „Interferenz“ sind dabei keine
fünfte bzw. sechste Pipeline-Säule, sondern Wirkungen innerhalb von S: gültige Zustände
werden übernommen, ungültige oder doppelte Zustände abgewiesen bzw. zurückgesetzt.

Aufruf: `python pipeline.py <input> <output> <log.csv>`

Kette: `lies_text → verarbeite → schreibe_atomar → hash_text → letzter_hash/log_anhaengen`

## I₀ (Invariante der ZTIS-Instanz)
Gleicher `input`-Inhalt ⇒ gleicher `output`-Inhalt **und** gleicher `sha256`.
Über beliebig viele Läufe: genau ein Log-Eintrag pro distinktem `output`-Hash.
Kaputtes Log ⇒ erkannt und als `.bak` gesichert, nie stiller Anhang.
(Zeitstempel ausgenommen.)

## Nachweis (zweistufig — das macht ihn stark)
**Stufe 1 — lokale Invarianten, isoliert (21/21 PASS):**
| Funktion | Invariante |
|---|---|
| `lies_text` | vollständiger Text ODER benannter Fehler; nie `""` bei fehlend/kaputt; leere Datei → `""` |
| `verarbeite` | rein **und** idempotent `f(f(x))==f(x)` (NFC → strip → upper) |
| `schreibe_atomar` | nach Return steht `text` vollständig unter `pfad` (temp + `os.replace`) |
| `hash_text` | reine Funktion; `x≠y ⇒ hash≠hash`; sha256, 64 hex |
| `letzter_hash` | `None` (fehlt/leer) ≠ `"CORRUPT"` (kaputt) ≠ echter Hash |

**Stufe 2 — Zusammenspiel, reale Ausführung (5 Läufe):**
1. neuer Input → 1 Log-Zeile
2. selber Input → `Skip`, 1 Log-Zeile, Output **byte-identisch** → Determinismus + idempotentes Log
3. Input geändert → neuer Eintrag, 2 Zeilen
4. Log mit Bytes zerstört → `CORRUPT` erkannt → `log.csv.bak` → frisches Log, 1 Zeile
5. Input fehlt → `FEHLER`, Exit 2

`I₀` wird **nicht** aus den Einzelbeweisen behauptet, sondern durch das Zusammenspiel separat gezeigt.

Messung: ~110 ms Gesamtlauf (fast alles Python-Start; die Kette selbst Mikrosekunden).

## Bekannte Grenzen (kein I₀-Defekt)
- `.bak` wird bei wiederholter Corruption überschrieben (kein Zeitstempel im Namen).
- Interne `\r\n` gehen unverändert durch → „gleicher Text, andere Zeilenenden" ergibt verschiedene Hashes.

## Aufgeschobene Erweiterungen — je ein eigener Auslöser
| Kandidat | Auslöser, der ihn rechtfertigt |
|---|---|
| Zeitstempel im `.bak`-Namen | ein zweiter Corruption-Fall tritt real auf und das erste Backup wäre überschrieben worden |
| `--verify`-Modus (Output zurücklesen, Hash gegen letzten Log-Eintrag, Drift melden) | es gibt einen echten Bedarf, einen früher erzeugten Output nachträglich zu prüfen |
| importierbarer Kern `run(input, output, log) -> hash` | ein zweiter Aufrufkontext will die Kette als Funktion nutzen (nicht als CLI) |

## Testdateien
`scratchpad/t_pipeline.py` (Stufe 1), `scratchpad/t_i0.ps1` (Stufe 2) — nicht Teil des Deliverables.

## PFAD-Protokoll (2026-09-19, Freigabe Roman: Baselines nachgezogen)

`pipeline.py` liegt jetzt unter `historical_backup/src/02_pipeline-tools/pipeline.py`. Der Inhalt ist
unverändert: das sha256-Präfix `8011a451` entspricht dem Siegel in `LOCK_ORDER.md`. Die Beschreibung
oben bleibt unverändert; `src/` ist dort als `historical_backup/src/` zu lesen.

```
BAUSTEIN: keiner (nur Ortsangabe, kein neuer Baustein)
AUSLÖSER: Umzug von `src/` nach `historical_backup/src/`
BELEG: 01_spezifikationen/LOCK_ORDER.md, Abschnitt „Versiegelter Stand": 8011a451
INVARIANTE: sha256[:8](pipeline.py) == 8011a451
```
