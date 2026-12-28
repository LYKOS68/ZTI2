# kern-engine — HANDOFF (Stand 2026-08-29, STATUS-KORREKTUR 2026-09-21)

**STATUS-KORREKTUR (2026-09-21):** Die unten beschriebene `kern_1..kern_5`-Kette existiert
in `engine.py` an diesem Pfad **nicht mehr** — die Datei wurde am 21.09.2026 ungetrackt
(kein Git-Commit vorhanden) durch eine andere Mechanik (`IPCBus`: WaitBlock+Capability+Dispatch)
überschrieben. Der historische `kern_1..5`-Quellstand ist nicht verloren, sondern unversehrt
unter `C:\Users\RPC\00_USER\t1\ztis\v2\ZTI\historical_backup\src\03_kern-engine\engine.py`
verifiziert (sha256-Präfix `7aea80d0`, deckt sich mit dem Siegel in `01_spezifikationen/LOCK_ORDER.md`).
Freigabe Roman: kein Zurückkopieren, kein Neubau von `kern_1..5` — Arbeitsrichtung ist der
Aufbau der MyOS-Stacks im aktiven `run01`-Baum, siehe `BASELINE.md`-Eintrag „MYOS-STACK-Protokoll
(2026-09-21)". Der Text unten beschreibt den eingefrorenen historischen Stand, nicht den
aktuellen Inhalt von `engine.py`.

**Status (historisch):** vollständige Kette `kern_1..kern_5` gebaut, jeder Kern einzeln als Beweisstück,
jeder Vorgänger bei jeder Erweiterung als Regression bestätigt. Eingefroren.

## Zweck
Kontextökonomie: eine dauerhaft wachsende Faktenbibliothek `x`, ein bewusst begrenzter
aktiver Kontext `y` (`|y| <= K_MAX_ZETTEL = 3`), ein Modell, das **nur** `y` sieht, und eine
Rückschreibung neuer Erkenntnisse — nur wenn sie ein Gate bestehen.
Engine-Operation: `(x+z, y)` — Bibliothek wächst, Kontext bleibt begrenzt.

## Invarianten der Gesamtkette
- **I**   monotones Wachstum — kein Fakt geht verloren
- **II**  `|y| <= K_MAX_ZETTEL`, unabhängig von `|Bibliothek|`
- **III** Integrität — `hash(read_file(pfad)) == hash(Absicht)` nach jedem Schreiben
- **ZUSATZ** jeder Fakt höchstens 1× → `kern_1` idempotent

## Die Kette
| Kern | = | neue Mechanik | Beweis | Prüfungen |
|---|---|---|---|---|
| `kern_1` | STORE | `kern_1(pfad, fakt)` — nur anhängen, dedup, Rücklese-Integrität | `02-kern_1.json` | I, III, Idempotenz |
| `kern_2` | RETRIEVE | `holen(pfad, bedarf)` → `list`, `len <= K` | `04-kern_2.json` | II (erstmals), Retrieval |
| `kern_3` | BUILD | `bauen(kontext, relevanz)` → `(block, herkunft)`, kein Bibliothekszugriff | `05-kern_3.json` | ZTI-5, 39/39 |
| `kern_4` | MODEL | `modellaufruf(block, herkunft, modell_fn, cache)` — Modell sieht nur `block` | `06-kern_4.json` | ZTI-5, 36/36; keine Rückschreibung |
| `kern_5` | WRITE-BACK | `rueckschreibung(pfad, ergebnis)` → Gate → `kern_1` = Delta | `07-kern_5.json` | Z/T/I/Delta, 29/29 |

`BEWEIS/01-read_file-ztis.json` — der wiederverwendete Lesekern (aus `pipeline.py` BASELINE-1).
`BEWEIS/03-lemma-stange.json` — math. Lemma `x-y` (Fehlmodus, NICHT die Engine-Invariante).

## Wiederverwendete Kerne (aus `ablage/files/pipeline.py` BASELINE-1)
`lies_text` (B1), `schreibe_atomar` (B3), `sha256` (B4) — **Korrektur (FIX, s.u.):** tatsächlich
keine Code-Abhängigkeit. `engine.py` definiert diese drei Funktionen erneut, textgleich, aber
ohne `import` aus `pipeline.py`. Es ist Duplikation, keine Wiederverwendung im technischen Sinn;
ändert sich `pipeline.py`, merkt `engine.py` das nicht. So belassen (Auslöser für eine Trennung
hinter einer gemeinsamen Schnittstelle liegt nicht vor, § 6.3 zusammenarbeit-gesetze.md) — hier
nur der Doku-Fehler korrigiert.

## Design-Entscheidungen
- `modell_fn` injizierbar, Default = deterministischer Offline-Stub `stub_modell`. Ein echtes
  Ollama-Backend ist ein austauschbarer Parameter, **nicht im Beweispfad**.
- `cache`-dict optional: identischer prompt → `wiederholt=True`, kein zweiter Modellaufruf.

## Ehrlichkeits-Grenzen
- `rueckschreibung`: „aus herkunft ableitbar" ist ein **Wort-Überlappungs-Proxy** — fängt
  erfundene Entitäten, prüft **keine** semantische Ableitbarkeit.
- Echo-Check im `kern_5`-Pfad durch Dedup abgedeckt (`herkunft ⊆ Bibliothek`), bleibt explizit.
- CRLF in der Bibliothek geht byte-genau durch; bricht keine Invariante (Helfer trimmen pro Zeile).
- `.upper()` in `pipeline.py`/nicht hier — die Engine normalisiert Fakten nur mit `strip`.

## Nicht gebaut (bewusst, je eigener Auslöser)
- **ChronoLoop-Integration** (`ablage/chrono-loop/loop.py`, 5 Säulen bewiesen) treibt `kern_5` bei WAKE.
- **Echtes Ollama-Backend** als `modell_fn` (localhost:11434) — Stub bleibt Default.
- Persistenz des `cache`; Zeitstempel/Audit-Log pro Lauf.
- Semantische statt Wort-Überlappungs-Ableitbarkeit im Gate.

## Wiedereinstieg
`python -c "from engine import kern_5; print(kern_5('./BIBLIOTHEK/test.txt','fakt','bedarf','')[5])"`
Regression: die `run_*.py` in scratchpad neu laufen lassen (nicht Teil des Deliverables).
