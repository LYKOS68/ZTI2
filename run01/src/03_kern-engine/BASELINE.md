# kern-engine — ENGINE BASELINE-1 + ZTI-RUNNER + OLLAMA ADAPTER (eingefroren 2026-08-29)

**Status: EINGEFROREN & GESPERRT.** Keine weitere Funktion, keine neue Säule, keine Modifikation.
Änderungen an diesem Stand nur nach ausdrücklicher Freigabe von Roman.

## Frozen chain

| Kern / Modul | Rolle | Datei/Funktion | Beweis | Prüfungen |
|---|---|---|---|---|
| `kern_1` | **STORE** | `engine.py: kern_1(pfad, fakt)` | `BEWEIS/02-kern_1.json` | I · III · Idempotenz — 9/9 |
| `kern_2` | **RETRIEVE** | `+ holen(pfad, bedarf)` | `BEWEIS/04-kern_2.json` | II erstmals · Retrieval — 20/20 |
| `kern_3` | **BUILD** | `+ bauen(kontext, relevanz)` | `BEWEIS/05-kern_3.json` | ZTI-5 — 39/39 |
| `kern_4` | **MODEL** | `+ modellaufruf(block, herkunft, modell_fn, cache)` | `BEWEIS/06-kern_4.json` | ZTI-5 — 36/36 |
| `kern_5` | **WRITE-BACK** | `+ rueckschreibung(pfad, ergebnis)` | `BEWEIS/07-kern_5.json` | Z/T/I/Delta — 29/29 |
| **ZTI-Runner** | **INTEGRATION** | `zti_runner.py: zti_step()` | `BEWEIS/08-zti_runner_integration.json` | Z₀ → T → I → Δ → Z₁ (Leerlauf/Schreiben/Störfall) — BESTANDEN |
| **Ollama-Adapter** | **HTTP-MODEL** | `ollama_adapter.py: make_ollama_fn()` | `BEWEIS/09-ollama_adapter_zti.json` | Z₀ → T(HTTP) → I(Gate) → Δ → Z₁ (Erfolg/Leer/Halluzination/ConnectionError) — BESTANDEN |

Zusätzlich eingefroren: `BEWEIS/01-read_file-ztis.json` (wiederverwendeter Lesekern),
`BEWEIS/03-lemma-stange.json` (math. Lemma, Fehlmodus — NICHT die Engine-Invariante).

## Invarianten (gelten für den gesamten eingefrorenen Stand)
- **I**   monoton — kein Fakt geht verloren: $x_{t+1} \ge x_t$
- **II**  $|y| \le K\_MAX\_ZETTEL = 3$, unabhängig von $|\text{Bibliothek}|$
- **III** `hash(read_file(pfad)) == hash(Absicht)` nach jedem Schreiben
- **ZUSATZ** jeder Fakt $\le 1\times \implies \text{kern\_1}$ idempotent
- **Konditionale Schließung** $Z_0 \to T \to I \to \Delta \to Z_1$ (präzisiert 2026-09-05, s. FIX-Protokoll unten):
  - Bit 1 $\implies$ Monotones Wachstum & State UPDATED
  - Bit 0 $\implies$ Byte-Gleichheit der Bibliothek, **sofern kein neuer Rohfakt vorlag** ($Z_1[\text{hash}] == Z_0[\text{hash}]$) & State CLEAN.
    Bit beschreibt ausschließlich das Rückschreibungs-Gate (`geschrieben`), nicht die Bibliothek als Ganzes: `kern_1` speichert einen neuen Rohfakt unabhängig davon, ob die abgeleitete Erkenntnis später abgelehnt wird. Präzise Bedingung: `(ang ODER geschrieben) ⟹ Wachstum` sonst `Byte-Gleichheit`.
  - Störfall $\implies$ Notbremse (Charlie-Reset), Zustand heilt zu CLEAN mit `konsistent() == True`
- **Realer Modell-Vertrag (Ollama):**
  - Echte HTTP-Payloads über Netzwerk-Socket (Port 11434 / REST API).
  - Timeout & Verbindungsfehler lösen Interferenz-Reset zu CLEAN aus, Bibliothek bleibt unberührt.
  - Leere Antwort & Halluzinationen lösen Bit 0 aus; Bibliothek bleibt byte-identisch **nur wenn der eingespeiste Rohfakt bereits bekannt war** — bei einem neuen Rohfakt wächst sie trotz Bit 0 (s. FIX-Protokoll 2026-09-05).

## Nachweis-Regel für die Baseline
Bei jeder späteren Erweiterung müssen alle sechzehn `BEWEIS/*.json` als Regression erneut BESTANDEN
sein und `kern_1..kern_5`, `zti_runner.py` sowie `ollama_adapter.py` byte-genau erhalten bleiben — sonst ist die Erweiterung ungültig.

## FIX-Protokoll (2026-09-04, Freigabe Roman: Kern-Logik entsperrt)
Ausgangslage: IDENTIFY/CRITERIA-Audit stellte fest, dass `zti_runner.py` den in `loop.py`
deklarierten und einzeln bewiesenen Steuerpfad (`Alpha → Bravo → Charlie/Delta`) nicht nutzt —
`BravoValidator` war im Integrationspfad toter Code. Referenzstelle: `05_zti-runner/zti_runner.py`
(alte Fassung, Zeile ~130) rief `loop.delta.process()` direkt auf, ohne `loop.bravo.process()`.

```
BAUSTEIN: zti_runner.loop_bit (Bravo-Wiedereinbindung)
AUSLÖSER: c — Invariante "gleiche deklarierte Steuerlogik" war nur durch Einbindung erzwingbar
BELEG: 05_zti-runner/zti_runner.py:130 (delta.process ohne Bravo-Aufruf, vor dem Fix)
INVARIANTE: bit==1 ⇒ (loop_bit = bravo.process(erkenntnis)) ∧
            (loop_bit==1 ⇒ state.status=="UPDATED") ∧ (loop_bit==0 ⇒ state.status=="CLEAN")
```

Änderung: In `zti_step()` wird bei `bit==1` zusätzlich `loop.bravo.process(rueck["erkenntnis"])`
aufgerufen. Nur bei `loop_bit==1` übernimmt `delta.process()` den Zustand als `UPDATED`; sonst
läuft `charlie.process()` (Reset zu `CLEAN`). Die Bibliothek selbst (Datei) ist davon **nicht**
betroffen — deren Gate bleibt ausschließlich `rueckschreibung()` in `engine.py`. `loop_bit` ist
neu im Rückgabewert von `zti_step()` sichtbar (`ergebnis["i"]["loop_bit"]`).

Regression vor dem Fix: 3/3 bestehende Beweise (`08`, `09`, `10`) BESTANDEN.
Regression nach dem Fix: dieselben 3/3 erneut BESTANDEN, byte-identisches Verhalten in allen
bisher geprüften Fällen (keine der bisherigen Test-Erkenntnisse verletzt Bravos Schema).
Zusätzlich ergänzt: `16-zti_corrupt_library.json` (fehlender Testfall aus CRITERIA-Audit:
lesbare, aber inhaltlich korrupte Bibliotheksdatei, unterschieden von "Datei fehlt").
Alle `BEWEIS/*.json`-Erzeuger (`test_zti_runner.py`, `test_zti_repeatability.py`,
`test_ollama_zti.py`, `test_zti_corrupt_library.py`) tragen jetzt zusätzlich `code_hash`
(sha256 über die tatsächlich geprüften Kern-Dateien) im Protokoll — bindet den Beweis an den
geprüften Code-Stand statt an eine reine Behauptung.

**`zti_runner.py` ist damit NICHT mehr byte-identisch mit dem Stand vom 2026-08-29** — das ist
die bewusste, freigegebene Änderung dieses FIX-Schritts. Ab hier gilt der neue Stand erneut als
eingefroren; weitere Änderungen wieder nur nach ausdrücklicher Freigabe von Roman.

## REMOVE-Protokoll (2026-09-04, Freigabe Roman: engine.py entsperrt)
Ausgangslage: IDENTIFY stellte fest, dass `engine.py` die Funktionen `lies_text`,
`schreibe_atomar`, `sha256` textgleich zu `pipeline.py` **neu definierte statt importierte**
(Duplikation ohne Code-Abhängigkeit, HANDOFF.md behauptete faelschlich Wiederverwendung).

```
BAUSTEIN: engine.py-Import aus pipeline.py (Entdopplung)
AUSLÖSER: a — dieselbe Logik an 2 Stellen (engine.py + pipeline.py), Auseinanderlaufen real
          (beide Kopien textgleich, aber nichts erzwang das)
BELEG: src/03_kern-engine/engine.py Zeilen 30-54 (alte Fassung) vs. src/02_pipeline-tools/pipeline.py Zeilen 27-65
INVARIANTE: engine.lies_text is pipeline.lies_text ∧ engine.schreibe_atomar is pipeline.schreibe_atomar
            ∧ engine.sha256(x) == pipeline.hash_text(x) fuer alle x (per Alias, nicht nur Zufall)
```

Änderung: `engine.py` importiert jetzt `lies_text`, `schreibe_atomar`, `hash_text as sha256`
direkt aus `pipeline.py` (Pfadauflösung wie in den übrigen Modulen: `PROJECT_ROOT` erst suchen,
dann `sys.path` ergänzen). Unbenutzte Imports `hashlib`, `os` entfernt (wurden nur von den drei
jetzt importierten Funktionen gebraucht). Öffentliche Schnittstelle `engine.lies_text` /
`engine.schreibe_atomar` / `engine.sha256` bleibt namentlich und im Verhalten unverändert.

Abhängigkeits-Check vor der Änderung: `grep -rn "from engine import" src/` → einzige Stelle
`05_zti-runner/zti_runner.py:34` (`kern_5, lies_text, sha256, stub_modell`) — alle drei
betroffenen Namen weiterhin vorhanden und funktionsgleich importierbar.

Regression nach der Änderung: alle vier Beweise (`08`, `09`, `10`, `16`) erneut BESTANDEN,
keine Verhaltensänderung feststellbar.

**`engine.py` ist damit ebenfalls NICHT mehr byte-identisch mit dem Stand vom 2026-08-29** —
zweite bewusste, freigegebene Änderung. `engine.py` hat ab jetzt eine echte Abhängigkeit zu
`pipeline.py` (`src/02_pipeline-tools/pipeline.py`), die vorher nicht bestand.

## FIX-Protokoll (2026-09-05, Freigabe Roman: zti_runner.py Prüfbedingung entsperrt)
Ausgangslage: ein realer Demo-Lauf (ein einzelner neuer, nicht dupliziert vorliegender Fakt,
dessen abgeleitete Erkenntnis vom Rückschreibungs-Gate abgelehnt wurde) erzeugte `bit=0`
UND eine veränderte Bibliothek (`lib_len` 3→4) — die bis dahin geltende Prüfbedingung
`bestanden = (Bit 0 ⟹ hash_nach == hash_vor)` behauptete dafür fälschlich `pass=False`.
Ursache: `bit` bildet ausschließlich das Rückschreibungs-Gate ab (`rueck["geschrieben"]`),
nicht die gesamte Bibliothek — `kern_1` (`engine.py`) speichert einen neuen Rohfakt aber
immer, unabhängig vom späteren Gate-Ergebnis der abgeleiteten Erkenntnis. Der bisherige
Test (`test_zti_runner.py`, Fall 1 „LEERLAUF") deckte nur den Unterfall „Fakt bereits
bekannt" ab, nicht den Unterfall „neuer Fakt, Ableitung abgelehnt".

```
BAUSTEIN: zti_runner.bestanden_bit0 (Praezisierung der Bit-0-Pruefbedingung)
AUSLÖSER: c — Invariante "Bit 0 ⟹ Bibliothek unveraendert" war nur durch eine
          Bedingung erzwingbar, die zwischen "Rohfakt gespeichert" (ang) und
          "Erkenntnis zurueckgeschrieben" (geschrieben) trennt
BELEG: src/05_zti-runner/zti_runner.py:150-156 (alte Fassung) vs. realer Demo-Lauf
       (neuer_fakt neu, Modellantwort mit Fremdwoertern -> bit=0, lib_len 3->4)
INVARIANTE (praezisiert): (ang ODER geschrieben) ⟹ Wachstum (lib_len_nach > lib_len_vor
           ∧ hash_nach != hash_vor); sonst ⟹ Byte-Gleichheit
```

Änderung: `zti_step()` berechnet `bestanden` jetzt über `lib_veraenderung_erwartet = ang
or geschrieben` statt über `bit` allein. `ang` (Rückgabe von `kern_5`, vorher verworfen)
wird zusätzlich im Rückgabewert sichtbar gemacht (`ergebnis["t"]["rohfakt_gespeichert"]`).
`bit` selbst bleibt unverändert das reine Rückschreibungs-Gate — nur die Prüfbedingung,
die daraus die erwartete Bibliotheksveränderung ableitet, wurde korrigiert.

Neuer Testfall: `test_zti_runner.py` FALL 4 (neuer Fakt, vom Gate abgelehnte Ableitung) —
reproduziert exakt den Befund-Lauf, prüft `bit==0 ∧ rohfakt_gespeichert==True ∧
lib_len wächst ∧ pass==True`.

Regression vor dem Fix: 4 Beweise (`08`, `09`, `10`, `16`) BESTANDEN (Fall 4 existierte
noch nicht). Regression nach dem Fix: alle 4 Beweise erneut BESTANDEN, inklusive des neuen
Falls 4 in `08-zti_runner_integration.json`; `09`, `10`, `16` unverändert bestanden (dort
lag durchgehend Bit×Bibliothek-Kopplung ohne den Lückenfall vor).

**`zti_runner.py` ist damit NICHT mehr byte-identisch mit dem Stand vom 2026-09-04** —
dritte bewusste, freigegebene Änderung. Verhalten der Engine (`engine.py`) unverändert;
betroffen ist ausschließlich die Prüf-/Meldelogik in `zti_runner.py` und die Invarianten-
Formulierung oben in diesem Dokument.

## BEFUND (2026-09-05, dokumentiert, Freigabe Roman: Code bleibt unberührt)

### ABCD-Rollen-Phasenversatz in `loop.py` / `zti_runner.py`

Geprüft gegen die verbindliche Legende aus `docs/chaos-docs` (A=Z=Zustand, B=T=Transformation,
C=I=Information, D=S=Syncpoint — Syncpoint bündelt Integration+Interferenz+Invarianten).

`loop.py:4-8` (Datei-Docstring, deckungsgleich mit dem Klassenaufbau ab Zeile 40) weist die
Rollen um eine Position verschoben zu:

| Rolle laut Doku | Zugewiesene Klasse (`loop.py`) | Legende erwartet |
|---|---|---|
| TRANSFORMATION (Z.5) | `AlphaGenerator` (Z.40) | Bravo (B=T) |
| INFORMATION (Z.6) | `BravoValidator` (Z.46) | Charlie (C=I) |
| INTERFERENZ (Z.8) | `CharlieGuard` (Z.69) | gehört zu Delta (D=S bündelt Interferenz) |
| INTEGRATION (Z.7) | `DeltaExecutor` (Z.62) | Delta (D=S bündelt Integration) — korrekt |

Dasselbe Muster (Entscheidungs-/Gate-Funktion liegt bei „I/Information" statt bei „D/Syncpoint")
auch in `engine.py:191-195` (`rueckschreibung()`), `zti_runner.py:123-124` (Kommentar „I: ...
Gate-Bit bestimmen"), und `src/06_gatter-nachweis/gatter_nachweis.py:8+53-64` (`eval_gate_I`
berechnet die Ja/Nein-Entscheidung; Block 4 „Phasen-Zähler Φ" erfüllt dagegen keine D-Funktion,
er zählt nur Takte).

**Entscheidung:** Code bleibt unverändert (`AlphaGenerator`/`BravoValidator`/`CharlieGuard`/
`DeltaExecutor` und ihre Aufrufstellen in `zti_runner.py` werden nicht umbenannt) — Begründung:
Schutz der 16 bestehenden Beweis-Dateien hat Vorrang vor einem Refactoring ohne neuen
funktionalen Auslöser (§6.3 zusammenarbeit-gesetze.md: kein Auslöser a/b/c belegt). Der
Phasenversatz gilt als historisch eingefroren zur Kenntnis genommen, nicht als zu behebender
Fehler im engeren Sinn (die Engine funktioniert korrekt, nur die Namensgebung weicht von der
Legende ab).

### Grenzen der Base-2-Informationsformel (`docs/chaos-docs/ULTIMATIVEFORMEL.md`)

Bei dem Versuch, $N_D$ (Anzahl Entscheidungs-Gates) für $I_{\mathrm{total}}(\varepsilon) = I_0
\cdot (1/\varepsilon)^{D_f} \cdot \log_2(N_D)$ real aus dem Code zu zählen, zeigte sich über
drei Zählversuche hinweg (11 → 10 → mind. 12), dass keine eindeutige, unstrittige Zahl vorliegt.
Nicht wegen Rechenfehlern, sondern weil zwei vorgelagerte Fragen ungeklärt sind — Details siehe
`ULTIMATIVEFORMEL.md`, Abschnitt „Grenzen der Parameter-Verankerung". Dieser Eintrag hier
verweist nur darauf; die Formel selbst gehört nicht zur Engine-Baseline und wird hier nicht
im Detail geführt.

## SLICE-Protokoll (2026-09-19, Freigabe Roman: C-Voll-Umbau, Slice 1)

Neuanlage (keine bestehende Datei verändert — alle oben gefrorenen Stände bleiben
byte-identisch, Siegel `regel-check` grün): `model_controller.py` (Controller+Handles
für Modell-Backends) + `test_model_controller.py` (8/8 Nachweise, exit 0).

```
BAUSTEIN: modellcontroller.handles (Modell-Backend-Registry)
AUSLÖSER: Roman-Direktive C (Override; kein a/b/c-Beleg — Skill-Rule-of-Three fuer
          diese Domaene nicht erfuellt, Gate-Domaene wegen Verhaltensdivergenz
          verworfen, Commands statisch) | Referenz: controller-handle-architecture
          SKILL.md + core-workflow.md + migration-workflow.md + handle-wrapping-patterns.md
BELEG: src/03_kern-engine/model_controller.py + test_model_controller.py (neu);
       wrap-statt-loeschen per Identitaet (Test 6/8: resolve() is engine.stub_modell)
INVARIANTE: engine.lies_text etc. unveraendert (Siegel) ∧ unbekannt->KeyError ∧
            duplikat->ValueError ∧ init idempotent ∧ Reihenfolge deterministisch
```

**`model_controller.py` + Test sind ab hier mit eingefroren;** weitere Slices wieder
nur nach ausdrücklicher Freigabe, je mit eigener Protokollzeile und Regression.

## STATUS-KORREKTUR (2026-09-21, real reproduziert): test_model_controller.py aktuell defekt

Historischer Zustand (19.09.2026, oben dokumentiert, bleibt unverändert stehen — war zum
damaligen Zeitpunkt real gültig): `test_model_controller.py` 8/8, exit 0.

Aktueller Zustand (21.09.2026, real ausgeführt in dieser Session):
```
python src/03_kern-engine/mechanisms/... test_model_controller.py
ImportError: cannot import name 'stub_modell' from 'engine'
  (C:\...\src\03_kern-engine\engine.py)
EXIT: 1
```
Ursache: dieselbe Wurzelursache wie beim bereits dokumentierten `zti_runner.py`-Defekt
(siehe MYOS-STACK-Protokoll weiter unten) — `engine.py` wurde am 21.09. ungetrackt durch
die `IPCBus`-Mechanik ersetzt, die kein `stub_modell` mehr definiert. Zum Zeitpunkt des
SLICE-Protokolls (19.09.) existierte `stub_modell` in `engine.py` noch — der 8/8-Befund von
damals war korrekt und wird nicht rückwirkend angezweifelt.

`model_controller.py` (Zeile 17: `from engine import stub_modell`) ist durch denselben
Importpfad betroffen — **Quellcode-Beleg vorhanden, kein eigener Ausführungslauf in dieser
Session behauptet.**

Betroffen (Sammelstand): `zti_runner.py` (bereits dokumentiert), `test_model_controller.py`
(real reproduziert, exit 1), `model_controller.py` (quellcodebelegt, nicht separat
ausgeführt). `engine.py`, `ollama_adapter.py`, `stange.py` sind strukturell unabhängig
(keine lokalen Imports) und von diesem Defekt nicht betroffen.

Keine Reparatur, keine Wiederherstellung von `stub_modell`/`kern_1..5`, keine
Dateiverschiebung in diesem Schritt — reiner Befund.

## KANON-Protokoll (2026-09-19, Freigabe Roman: Kanon-YAML nach 01_spezifikationen, Lexikon und Baselines nachgezogen)

Nur Spezifikationsdateien geändert oder angelegt. Kein Code unter dieser Baseline berührt: alle 8
Siegel aus `LOCK_ORDER.md` sind am neuen Ort (`historical_backup/`) byte-gleich (sha256-Präfix-
Vergleich, 8/8 OK). Die Regressionsregel greift damit nicht; es wurde kein Beweis-Skript neu ausgeführt.

```
BAUSTEIN: kanon-yaml (ABCD.yaml, ZTI.yaml, ZOOM+SEK.yaml) + KANONISCHES-LEXIKON v5 + MINIMAL-CORE v6
AUSLÖSER: a (gleiche Zuordnung an >= 2 Stellen, Auseinanderlaufen ist Bug-Risiko): Zoom stand als
          Identität (Meso=Z, Makro=T, Mikro=I, Meta_Nano=S) in KANONISCHES-LEXIKON und MINIMAL-CORE
          und vermischte Raum (Zoom) mit Zeit (Sektion) und Handlung (Layer)
BELEG: 01_spezifikationen/KANONISCHES-LEXIKON.yaml:45 (ZTIS.ZOOM) und MINIMAL-CORE.yaml:45
       (direktive.ZOOM), beide entfernt und als `zoom_zuordnung` ausgelagert; die Rohdateien waren
       als YAML ungültig (PyYAML bricht in Zeile 1 ab, chaos-werkstatt/00_input/ABCD.yaml)
INVARIANTE: ebenen_gesetz identisch in ABCD/ZTI/ZOOM+SEK (G1) ∧ sektionen und Permutationen in
            ABCD == ZOOM+SEK (G2, G3) ∧ zoom_zuordnung in Lexikon und MINIMAL-CORE ==
            ABCD.zuordnung.anker (L3, L4) ∧ 8/8 Siegel unverändert
```

Für jede dieser Invarianten wurde ein absichtlich verletzter Testfall gebaut und gefangen.

### BEFUND-Bezug (nicht aufgelöst, Code unberührt)

- `ZOOM+SEK.yaml` O1: bit_0 führt dort `CHARLIE.RESET` aus, `ABCD.yaml` `DELTA.RESET`. Das ist derselbe
  Rollenversatz wie im BEFUND „ABCD-Rollen-Phasenversatz" oben. Entscheidung offen.
- `ZOOM+SEK.yaml` O2: das Matrix-Beispiel S5 zeigt BIT 1 mit STATUS CLEAN, `bit_1` verlangt UPDATED. Offen.

### PFAD-Zuordnung (Umzug vor diesem Eintrag; der Text oben bleibt unverändert)

| Alt | Neu |
|---|---|
| `src/` | `historical_backup/src/` |
| `mvr/` | `historical_backup/mvr/` |
| `experimente/` | `historical_backup/experimente/` |
| `docs/chaos-docs/ULTIMATIVEFORMEL.md` | `chaos-werkstatt/ZTI-Modell/ULTIMATIVEFORMEL.md` |
| `docs/chaos-docs/` (Rest) | `chaos-werkstatt/ZTI-Modell/` und `chaos-werkstatt/Chaos-Ordner/hawkingGPT/` |

## MYOS-STACK-Protokoll (2026-09-21, Freigabe Roman: engine.py-Ersatz akzeptiert, kein Neubau von kern_1..5)

Ausgangslage: `engine.py` an diesem Pfad wurde ungetrackt (kein Git-Commit) durch eine neue
Mechanik ersetzt, bevor dieser Eintrag geschrieben wurde — Verstoß gegen „Sichern vor Eingriff"
(zusammenarbeit-gesetze.md §12), nachträglich festgestellt, nicht vorher freigegeben. Die alte
`kern_1..kern_5`-Kette ist dadurch nicht verloren: unversehrt verifiziert unter
`C:\Users\RPC\00_USER\t1\ztis\v2\ZTI\historical_backup\src\03_kern-engine\engine.py`
(sha256-Präfix `7aea80d0`, identisch mit dem Siegel oben). Freigabe Roman: kein Zurückkopieren,
kein Neubau — die alte Kette bleibt historische Referenz, `engine.py` bleibt der neue Stand.
`zti_runner.py` (`from engine import kern_5, lies_text, sha256, stub_modell`) ist dadurch aktuell
nicht lauffähig (ImportError) und bewusst unangetastet gelassen, kein Fix in diesem Schritt.

Fünf MyOS-Stacks real im aktiven `run01`-Baum nachgewiesen, jeweils selbst ausgeführt (nicht nur behauptet):

```
BAUSTEIN: object_manager (Slot/Generation-Handle, MyOS myobject.c-Vertrag)
AUSLÖSER: c — Invariante "kein Zugriff auf zerstörten Zustand" nur durch opakes Handle
          mit Generation-Prüfung erzwingbar
BELEG: src/03_kern-engine/mechanisms/object_manager.py + mechanisms/test_object_manager.py, exit 0
       (selbst ausgeführt 2026-09-21: register->OBJ-1-1, add_ref, deref x2, altes
       Handle nach Zerstörung hart abgelehnt)
INVARIANTE: deref() bei ref_count==0 ⟹ Slot gelöscht ∧ jeder weitere Zugriff über das alte
            Handle ⟹ InvalidHandleError (Generation-Mismatch oder leerer Slot)
```

```
BAUSTEIN: waitblock (Condition-basiertes ressourcenfreies Warten, MyOS winbase.c/WaitBlock-Vertrag)
AUSLÖSER: c — Invariante "kein Aufwachen ohne echten Zustandswechsel" nur durch Pre-Wake-Check
          im Schleifenkopf erzwingbar
BELEG: src/03_kern-engine/waitblock_smoke.py, exit 0 (selbst ausgeführt 2026-09-21:
       False-Wakeup ignoriert, echtes WAKE-Signal setzt fort)
INVARIANTE: signal_only() ohne status-Änderung ⟹ Waiter bleibt blockiert ∧ set_status("WAKE")
            ⟹ Waiter verlässt wait() genau einmal
ZTIS-VERTRAG (extrahiert 2026-09-21, geprüft gegen 01_spezifikationen/{MINIMAL-CORE,KANONISCHES-LEXIKON}.yaml):
  Z = state["status"] (waitblock_smoke.py:6-8) | T = state["status"]="WAKE" (Z. 44, trigger_real_wakeup)
  S = Z. 18-22, if state["status"]=="WAKE": break (bindende PASST-REIN?-Entscheidung)
  I = OFFEN in waitblock_smoke.py — Zielwert "WAKE" ist hartcodiertes Literal, kein entfernbarer
      Adressierungs-Parameter (Test: Information entfernen -> weiß T noch, worauf angewendet? Hier: nein,
      da nichts entfernbar ist).
  ABWEICHUNG (real, nicht geglättet): dieselbe Mechanik liegt in 04_chrono-loop/minimal_waitblock.py mit
  einem ECHTEN I vor — MinimalWaitBlock.wait_for(self, target_status: str) führt den Zielstatus als
  veränderbaren Parameter, der bestimmt, worauf gewartet wird (parallel zu object_manager._decode_handle
  und queue_smoke._find_match_locked). Zwei reale Implementierungen desselben Stacks im selben Baum haben
  damit NICHT denselben Vertragsumfang — waitblock_smoke.py ist eine reduzierte Variante ohne I.
```

```
BAUSTEIN: ipc_bus + capability_gate (Post/Dispatch mit Rechteprüfung, MyOS ipc.c/capability.c-Vertrag)
AUSLÖSER: c — Invariante "Zustellung nur bei ausreichendem Rechtelevel" nur durch Prüfung
          vor dem Queue-Eintrag erzwingbar
BELEG: src/03_kern-engine/ipc_smoke.py, exit 0 (selbst ausgeführt 2026-09-21: ALPHA->BRAVO
       zugelassen, BRAVO->DELTA mit sender_cap<target_cap verweigert, DELTA->ALPHA zugelassen)
INVARIANTE: sender_cap < target_cap ⟹ post() liefert False, keine Queue-Wirkung ∧
            sender_cap >= target_cap ⟹ Nachricht in Zielqueue, per dispatch() zustellbar
ABWEICHUNG (dokumentiert, nicht behoben): MyOS prüft gegen explizite Ziel-Whitelist/Wildcard,
ZTI prüft ordinal (sender_cap < target_cap) — funktional ähnlich, nicht dieselbe Mechanik.
```

```
BAUSTEIN: myqueue (Lane/Prioritäts-Selektion mit ressourcenfreiem Wait, MyOS myqueue.c-Vertrag)
AUSLÖSER: c — Invariante "Selektion nach Kriterium, kein reines FIFO" nur durch eigenständige
          Datenstruktur erzwingbar (nicht durch queue.Queue abbildbar)
BELEG: src/03_kern-engine/queue_smoke.py (neu), 4/4 Testfälle, exit 0
INVARIANTE: post() bei Vollzustand ⟹ DROP (dropped++) ∧ peek_select() verändert Queue-Länge
            nicht ∧ wait_select() ohne Treffer blockiert ≥ Timeout ∧ wait_select() wacht nur
            bei exaktem Kriterien-Match auf
```

```
BAUSTEIN: processhost (echte subprocess-Grenze mit stdin/stdout-Transport, MyOS processhost.c-Vertrag)
AUSLÖSER: c — Invariante "getrennter Adressraum, keine In-Process-Emulation" nur durch echten
          subprocess.Popen erzwingbar
BELEG: src/03_kern-engine/mechanisms/processhost_smoke.py + mechanisms/processhost_child.py (neu), 4/4 Testfälle,
       exit 0 (Host-PID 9692 ≠ Child-PID 31812, real gemessen)
INVARIANTE: spawn() ⟹ child_pid ≠ host_pid ∧ Antwort trägt fremde PID ∧ Anfrage-Antwort-
            Zuordnung korrekt bei sequenziellen Requests ∧ terminate() ⟹ realer Exit-Code
            messbar ∧ state == EXITED
```

```
BAUSTEIN: dispatch_table (Index→Funktionsadresse-Dispatch, MyOS main.c/message.h-Vertrag, Input-Service)
AUSLÖSER: c — Invariante "kein Suchen/Iterieren im Dispatch-Pfad" nur durch direkte
          Array-Indexierung mit Bounds+Präsenz-Gate erzwingbar
BELEG: src/03_kern-engine/dispatch_smoke.py (neu), 4/4 Testfälle, exit 0
       (selbst ausgeführt 2026-09-21: 4/4 Index-Treffer korrekt, Konstruktionsbeweis
       "keine Schleife in dispatch()" per inspect.getsource, out-of-bounds/unregistriert/
       negativ alle kontrolliert False, 5/5 deterministische Wiederholung)
INVARIANTE: 0 <= index < size ∧ table[index] ≠ None ⟹ dispatch() ruft genau diesen Handler
            ∧ (index außerhalb Bereich ∨ table[index] == None) ⟹ False, kein Crash
            ∧ dispatch() enthält keine for/while-Schleife (Quelltext-verifiziert, nicht nur
            verhaltensgeprüft)
ZTIS-VERTRAG:
  Z = eingehender Index | T = Handler-Ausführung (handler(*args))
  I = _table-Zuordnung (Index → Handleradresse) — starker I-Beleg: entfernbar/parametrisierbar,
      bestimmt worauf T angewendet wird (Test bestanden, im Unterschied zu waitblock_smoke.py)
  S = Bounds- und Präsenz-Gate vor jedem Aufruf
GELTUNG: Nur der Input-Service-Kontext (MyOS main.c handler_table) ist damit belegt. Keine
Aussage über IPC (find_proc, lineare Suche), HWND, Calculator (switch(action)) oder Editor —
diese vier bleiben eigene, noch nicht gebaute Bausteine mit potenziell abweichendem Mechanismus
(z. B. IPC hat aktuell lineare Suche statt Index-Dispatch — realer Unterschied, nicht behoben).
```

```
BAUSTEIN: ipc_hash_lookup (Ziel-ID→Prozessobjekt über Hash-Bucket+Kette, MyOS
          ipc.c::find_proc_unlocked-Vertrag)
AUSLÖSER: c — Invariante "keine Zielsuche über Vollscan" nur durch Bucket-Adressierung
          + kurze Kette erzwingbar; bewusst getrennt von ipc_dispatch()s Vollscan (anderer
          Mechanismus, eigener Zweck: Verarbeitung aller Queues, nicht Zielauflösung)
BELEG: src/03_kern-engine/ipc_hash_lookup_smoke.py (neu), 5/5 Testfälle, exit 0
       (selbst ausgeführt 2026-09-21: Treffer, Hash-Kollision im selben Bucket korrekt
       unterschieden, unbekannte ID -> None, 5/5 deterministische Wiederholung,
       Konstruktionsbeweis "kein Vollscan über alle Buckets" per inspect.getsource)
INVARIANTE: registriert(id, obj) ⟹ lookup(id) liefert genau obj ∧ nicht registriert ⟹
            lookup(id) == None ∧ lookup() iteriert nur die Kette EINES Buckets, nicht
            alle registrierten Objekte ∧ Ergebnis deterministisch bei wiederholtem Aufruf
ZTIS-VERTRAG:
  Z = bus->hash[]/procs[]-Zustand (hier: _buckets-Liste) | T = register() fügt in Bucket-Kette ein
  I = Bucket-Adressierung (target_id -> Bucket-Index) — bestimmt, welche Kette durchlaufen wird
  S = Kettendurchlauf-Treffer (id_hash==h ∧ id matcht) ⟹ Objekt, sonst NULL
GELTUNG: Ausschließlich die Zielauflösung (find_proc_unlocked/find_proc_locked-Äquivalent).
NICHT enthalten, bewusst getrennt: Capability-Gate (cap_allows_ipc, bereits in Baustein 3
belegt), Ringpuffer-Zustellung (queue_count/queue_tail/IPC_QUEUE_SIZE), ipc_dispatch()s
Vollscan über bus->count — das sind eigene Mechanismen mit eigenem Zustand, nicht Teil
dieses Bausteins. find_proc_locked() wurde verifiziert als reiner Mutex-Wrapper um
find_proc_unlocked(), keine zweite Implementierung — vorheriger OFFEN-Punkt geklärt.
```

Nicht gebaut (bewusst, kein Auslöser vorliegend): Window/GDI, Service-Lifecycle — keine
konkrete Anforderung in `run01` belegt diese Stacks, § 6.3 zusammenarbeit-gesetze.md.
IPC-Ringpuffer-Zustellung (queue_count/queue_tail/IPC_QUEUE_SIZE), ipc_dispatch()-Vollscan,
HWND-Dispatch, Calculator-Dispatch, Editor-Dispatch — real als Kandidaten identifiziert
(app_calc.c, app_editor.c, ipc.c-Ringpuffer verifiziert vorhanden), aber noch nicht gebaut;
jeder braucht eigene Schritt-Definition vor Implementierung.

## ABCD/ZTI-II-DEMONSTRATION (2026-09-21, Freigabe Roman: ein Kern, fünf reale MyOS-Substrate,
zwei Beweisebenen)

Zweck: nachweisen, dass derselbe Ausführungskern (01_spezifikationen/ABCD.yaml,
01_spezifikationen/ZTI.yaml) auf fünf strukturell verschiedene, real verifizierte
MyOS-Mechanismen angewendet werden kann — "Mechanismus wechselt, Prüf-/Bindungslogik
bleibt invariant". Zwei getrennte Beweisebenen pro Mechanismus:

- **ABCD-Ebene** (`ABCD.yaml`): drei Worker (ALPHA/BRAVO/CHARLIE) laufen unbedingt in Reihe,
  DELTA synthetisiert EIN Bit am Ende, `bit_1⟹APPLY(UPDATED)` / `bit_0⟹RESET(CLEAN)`.
- **ZTI-II-Ebene** (`ZTI.yaml`): strengere Kette `Z→BIT→T→BIT→I→BIT→II→BIT→COMMIT`, VIER
  unabhängige atomare Schranken; bei `0` sofortiger DROP, Folgestation läuft nachweislich
  NICHT (nicht nur behauptet — per Test verifiziert, dass die überfahrene Station gar nicht
  aufgerufen wurde); `COMMIT` nur wenn alle vier Bits `=1`.

Methodische Grundlage (bereits vorhandene Dateien, real gelesen, nicht verändert):
`src/06_gatter-nachweis/gatter_nachweis.py` (Stufe 1: deterministischer Takt-Schritt über
Z/T/I/Φ-Register, `takt_schritt()` liefert Gate-Bit + Konsistenzprüfung) und
`zti-software/julien-loewencodex/checks/instrumente/check_j_ztis_hardware.py` +
`check_j_invariant_domains.py` (Stufe 2: Beweis A=Repräsentierungsinvarianz,
B=RTL(v)=F_formal(v), C=FPGA(v)=F_formal(v) — C bleibt dort ausdrücklich OFFEN, nicht aus
A/B abgeleitet). Diese drei Dateien sind vorbestehende, unabhängig verifizierbare
Beweis-/Trennungsschicht — nicht Teil dieser Session, hier nur als Methodik-Referenz zitiert.

Alle zehn Nachweise unten wurden in dieser Session selbst über PowerShell ausgeführt
(`python <datei>`, `EXIT CODE: 0` real zurückgegeben, kein reines Referat):

| # | Mechanismus | ABCD-Beleg | ZTI-II-Beleg |
|---|---|---|---|
| 1 | Object (`myobject.c`-Vertrag) | `ABCD/abcd_object_smoke.py`, 4/4, exit 0 | `ZTI-II/zti2_object_smoke.py`, 6/6, exit 0 |
| 2 | Queue (`myqueue.c`-Vertrag) | `ABCD/abcd_queue_smoke.py`, 4/4, exit 0 | `ZTI-II/zti2_queue_smoke.py`, 6/6, exit 0 |
| 3 | Capability/Datei-I/O (`capability.c`-Vertrag) | `ABCD/abcd_capability_smoke.py`, 5/5, exit 0 | `ZTI-II/zti2_capability_smoke.py`, 6/6, exit 0 |
| 4 | IPC-Hash-Lookup (`ipc.c::find_proc_unlocked`-Vertrag) | `ABCD/abcd_ipc_hash_lookup_smoke.py`, 4/4, exit 0 | `ZTI-II/zti2_ipc_hash_lookup_smoke.py`, 6/6, exit 0 |
| 5 | Index-Dispatch (`main.c`/`message.h`-Vertrag) | `ABCD/abcd_dispatch_smoke.py`, 6/6, exit 0 | `ZTI-II/zti2_dispatch_smoke.py`, 6/6, exit 0 |

Jeder ZTI-II-Nachweis prüft pro Mechanismus sechs Fälle: alle 4 Bits=1→COMMIT;
`bit_z_t=0`→sofortiger DROP; `bit_t_i=0`→T lief, I nicht; `bit_i_ii=0`→I lief, II nicht;
`bit_ii_commit=0`→RESET/CLEAN, kein COMMIT (Reibungs-/Dedupe-/Traversal-Veto je nach
Mechanismus); deterministische Wiederholung.

Während der Implementierung real gefundener und behobener Fehler (kein Nebeneffekt,
eine Zeile): `abcd_capability_smoke.py` prüfte die Pfadgrenze zunächst nur gegen `/`
(Linux-Original), scheiterte unter Windows (`os.sep == '\\'`) — behoben durch
`path[len(allowed)] in ("/", os.sep)`; derselbe Fix wurde in `zti2_capability_smoke.py`
von Anfang an mitgeführt.

**Klassifikation der fünf ursprünglichen Z/T/I/S-Bausteine (Object/Queue/IPC-Capability/
Queue-Alt/ProcessHost/Dispatch, oben im Dokument) gegenüber dieser ABCD/ZTI-II-Demonstration:**
unterschiedliche Nachweisebenen, keine Dopplung — die früheren Einträge belegen Z/T/I/S als
strukturelle Rollen im jeweiligen Code, diese Demonstration belegt zusätzlich die
ausführbare ABCD- bzw. ZTI-II-Ablaufsteuerung (Worker-Reihenfolge, Bit-Gates, COMMIT/RESET)
über denselben Code.

Offen, unverändert: O1 (`bit_0`-RESET-Zuständigkeit CHARLIE vs. DELTA) und O2
(`BIT:1`/`STATUS:CLEAN`-Widerspruch im S5-Beispiel) — beide in `ZOOM+SEK.yaml` selbst als
nicht aufgelöst markiert, hier nicht entschieden, nicht vermischt.

## HARDWARE-BEWEISSCHICHT (2026-09-21, Freigabe Roman: Methodik aus gatter_nachweis.py +
check_j_ztis_hardware.py/check_j_invariant_domains.py auf MyOS-ZTI-Kern angewendet)

Zweck: den bereits bewiesenen MyOS-ZTI-Kern (Z/T/I/S → ABCD → ZTI-II) zusätzlich in die
A/B/C-Beweisform überführen, die die vorbestehenden Dateien `src/06_gatter-nachweis/
gatter_nachweis.py` und `zti-software/julien-loewencodex/checks/instrumente/
check_j_ztis_hardware.py`/`check_j_invariant_domains.py` bereits vormachen (real gelesen,
nicht verändert): A=Repräsentationsinvarianz, B=RTL(v)=F_formal(v) über viele deterministische
Vektoren, C=physische Hardware, dort wie hier ausdrücklich OFFEN, nicht aus A/B abgeleitet.

Erster (und bisher einziger) Mechanismus, für den diese Ebene real durchgeführt wurde:

```
BAUSTEIN: hardware_beweis_dispatch (A/B/C-Beweisschicht für Index-Dispatch)
AUSLÖSER: c — Invariante "RTL(v)=F_formal(v) über deterministische Vektormenge" nur durch
          eigenständiges Register-/Takt-Modell + reine Formalfunktion erzwingbar
BELEG: src/03_kern-engine/hardware_beweis_dispatch.py (neu), exit 0
       (selbst ausgeführt 2026-09-21: Beweis A bestanden — int-Index vs. One-Hot-Kodierung
       liefern identisches F_formal-Ergebnis, korrupte Kodierung -> kontrolliert 0, kein
       Crash; Beweis B bestanden — 1050 deterministische Vektoren (3 Konfigurationen,
       Größen 4/8/16), 0 Abweichungen RTL vs. F_formal; Beweis C -> OFFEN, ausdrücklich
       nicht als durchgeführt behauptet, keine physische Hardware vorhanden)
INVARIANTE: canon(x)=canon(y) ⟹ F_formal(x,·)=F_formal(y,·) (Beweis A) ∧
            ∀v ∈ Vektormenge: RTL.takt_schritt(v) == F_formal(v) (Beweis B) ∧
            F_formal() führt keinen Handler aus, kein Seiteneffekt (per Konstruktion)
GELTUNG: Ausschließlich Index-Dispatch. Die übrigen vier Mechanismen (Object, Queue,
Capability/Datei-I/O, IPC-Hash-Lookup) besitzen bisher KEINE Hardware-Beweisschicht — nicht
implizit aus diesem Nachweis ableitbar, jeder bräuchte eine eigene F_formal()/RTL-Instanz.
```

Zweiter Mechanismus mit dieser Beweisschicht (2026-09-21, real ausgeführt):

```
BAUSTEIN: hardware_beweis_ipc_hash_lookup (A/B/C-Beweisschicht für IPC-Hash-Lookup)
AUSLÖSER: c — dieselbe Invariante wie bei hardware_beweis_dispatch, hier auf Bucket+Register-
          Kette statt Index-Array angewendet
BELEG: src/03_kern-engine/hardware_beweis_ipc_hash_lookup.py (neu), exit 0
       (selbst ausgeführt 2026-09-21: Beweis A bestanden — int-ID vs. {"id": x}-Kodierung
       liefern identisches F_formal-Ergebnis, inkl. invalid-Fall und fehlerhafter
       Repräsentation; Beweis B bestanden — 1050 deterministische Vektoren (3
       Bucket/Ketten-Konfigurationen), 0 Abweichungen RTL vs. F_formal; Beweis C -> OFFEN)
INVARIANTE: canon(x)=canon(y) ⟹ F_formal(x,·)=F_formal(y,·) (Beweis A) ∧
            ∀v ∈ Vektormenge: RTL.takt_schritt(v) == F_formal(v) (Beweis B) ∧
            F_formal() bindet kein Objekt, kein Seiteneffekt (per Konstruktion)
GELTUNG: Ausschließlich IPC-Hash-Lookup. RTL-Modell nutzt begrenzte Register-Kettenlänge
(max_chain=4, analog realer Hardware-Grenzen wie IPC_MAX_PROCS) — Testkonfigurationen bleiben
innerhalb dieser Grenze, keine Aussage über unbegrenzte Kettenlängen. Object, Queue,
Capability/Datei-I/O weiterhin ohne Hardware-Beweisschicht.
```

Damit übertragbar bestätigt: dieselbe A/B/C-Methodik funktioniert an einem zweiten,
strukturell ähnlichen (adressierend, seiteneffektfrei) MyOS-Mechanismus, ohne Anpassung der
Kernmethodik — nur der jeweilige `F_formal()`/RTL-Aufbau ist mechanismusspezifisch neu.

Dritter Mechanismus, mit wichtiger Abgrenzung (2026-09-21, real ausgeführt, ein echter Bug
während der Implementierung gefunden und behoben — zu wenige Vektoren, 378 statt ≥1000,
Wertebereich erweitert):

```
BAUSTEIN: hardware_beweis_queue_select (A/B/C-Beweisschicht für Queue-SELECT)
AUSLÖSER: c — dieselbe Invariante, hier auf Lane/Filter-Stage-Kriterium statt ID/Index
          angewendet
BELEG: src/03_kern-engine/hardware_beweis_queue_select.py (neu), exit 0
       (selbst ausgeführt 2026-09-21: Beweis A bestanden — (lane,fs)-Tupel vs.
       {"lane":..,"filter_stage":..}-Dict liefern identisches F_formal-Ergebnis; Beweis B
       bestanden — 1152 deterministische Vektoren, 0 Abweichungen RTL vs. F_formal; Beweis
       C -> OFFEN)
INVARIANTE: canon(x)=canon(y) ⟹ F_formal(x,·)=F_formal(y,·) (Beweis A) ∧
            ∀v ∈ Vektormenge: RTL.takt_schritt(v) == F_formal(v) (Beweis B)
GELTUNG: Deckt AUSSCHLIESSLICH die SELECT/peek_select-Seite von Queue ab (Lookup nach
Kriterium — strukturell dieselbe Klasse wie Dispatch/Hash-Lookup: adressierend,
seiteneffektfrei). Die POST/Kapazitäts-Gate-Seite (atomarer Zustandsübergang, keine
Adressierung) ist eine ANDERE Beweisklasse und durch diesen Nachweis NICHT abgedeckt —
bewusst nicht vermischt, kein Anspruch auf "Queue vollständig hardware-bewiesen".
```

**Klassifikation der Beweisklassen (Zwischenstand, aus realer Analyse):** „adressierend +
seiteneffektfrei" (Dispatch, IPC-Hash-Lookup, Queue-SELECT — 3 Mechanismen, A/B/C real
bewiesen) vs. „atomares Zustandsgate" (Queue-POST — noch offen) vs. „sequenzieller
Lebenszyklus-Pfad" (Object, ProcessHost — strukturell andere Invarianzebene, noch offen,
erfordert eigene Beweisformulierung, kein einfacher `F_formal()`-Umbau).

## PROCESSHOST — STRUKTURANALYSE (2026-09-21, real verifiziert gegen processhost.c, kein
Beweis gebaut — Ergebnis ist "nicht durch bisherige Beweisformen abgedeckt", nicht "unbeweisbar")

Real verifizierte Übergangstabelle (`Vorbedingung → Gate-Prädikat → Bit → Transition? →
neuer Zustand → Return-Wert`), aus `processhost.c` wörtlich zitiert:

| Funktion | Vorbedingung | Gate-Prädikat | Bit | Transition? | neuer Zustand | Return |
|---|---|---|---|---|---|---|
| `Track` | keine | keiner belegt | 1 | ja | `RUNNING` | — |
| `Poll` | `RUNNING` | `r==osPid` | 1 | ja | `REAPED` | `TRUE` |
| `Poll` | `RUNNING` | `errno==ECHILD` | 1 | ja | `LOST` | `TRUE` |
| `Poll` | `RUNNING` | `r==0` | 0 (Guard/DROP) | nein | unverändert | `TRUE` |
| `Poll` | `RUNNING` | sonstiger `errno` (z. B. `EINTR`) | 0 (echter Fehler) | nein | unverändert | `FALSE` |
| `Poll` | final (`ph_state_is_final`) | `alreadyFinal` | 0 (Kurzschluss) | nein | unverändert | `TRUE` + Cleanup |
| `Terminate` | nicht-final | keiner (unbedingt) | 1 | ja | `KILLED` | `TRUE` |
| `Terminate` | final | `alreadyFinal` | 0 (Kurzschluss) | nein | unverändert | `TRUE` + Cleanup |

Sieben real belegte Fälle. Wichtig, nicht verloren gehen lassen: `r==0` (Guard/DROP,
`TRUE`) und sonstiger `errno` (echter Fehler, `FALSE`) sind beide `bit=0`, aber semantisch
verschieden — beide unter einem Bit zusammenzufassen würde Information entfernen.

**Ergebnis:** `Track`/`Poll`/`Terminate` sind ereignisbezogene, nicht sequenziell
voneinander abhängige Pfade — keine `Z→T→I→II→COMMIT`-AND-Kette wie bei den fünf bereits
ABCD/ZTI-II-bewiesenen Mechanismen. Auch keine reine seiteneffektfreie
Klassifikationsfunktion für den gesamten Mechanismus (echte Zustandsmutation je nach Event).
Weder die 4-Bit-ZTI-II-Form noch die A/B/C-Hardwareform passt ohne Informationsverlust oder
Erfindung.

**Beweisform: OFFEN / strukturell eigenständig.** Nicht "nicht durch bisherige Beweisformen
abgedeckt" mit "unbeweisbar" verwechseln — eine ProcessHost-eigene Beweismethode (z. B. je
Event ein eigenes `F_formal`, oder eine Guard-Fallunterscheidungs-Form statt einer linearen
Kette) ist möglich, wurde hier aber bewusst nicht erfunden, um keine Form zu erzwingen, die
der reale Code nicht trägt. `EXITED`-Zustand bleibt zusätzlich als "Setter im gelesenen
Quellausschnitt nicht belegt" vermerkt, nicht in die Analyse aufgenommen.

Keine Codeänderung, kein neuer Beweis-Baustein in diesem Schritt — reine Strukturanalyse.

## WAITBLOCK — I-VOLLSTÄNDIGER ZWEITER VERTRAG (2026-09-21, Freigabe Roman: minimal_waitblock.py
als I-vollständige Implementierung, waitblock_smoke.py bleibt unverändert mit I=OFFEN)

`waitblock_smoke.py`s `I=OFFEN`-Befund (oben im Dokument) bleibt historisch korrekt und
unverändert stehen — wird NICHT rückwirkend geschlossen. `04_chrono-loop/minimal_waitblock.py`
ist eine andere Implementierung desselben Mechanismus mit echtem, parametrisiertem I
(`wait_for(self, target_status: str)`) und bekommt einen eigenen, zweiten Nachweis:

```
BAUSTEIN: abcd_waitblock (ABCD-Kette für minimal_waitblock.py, echtes I=target_status)
AUSLÖSER: c — Invariante "I muss entfernbar/parametrisierbar sein" nur durch
          minimal_waitblock.py erfüllbar, nicht durch waitblock_smoke.py (dort hartcodiert)
BELEG: src/03_kern-engine/ABCD/abcd_waitblock_smoke.py (neu), 4/4 Testfälle, exit 0
       (selbst ausgeführt 2026-09-21: SET erreicht Ziel -> BIT=1; SET auf falschen Status ->
       BIT=0; SIGNAL_ONLY trotz zufällig passendem Status -> BIT=0 (Spurious-Wakeup-Schutz,
       nur echte Transition bindet); zwei verschiedene target_status bei gleicher Transition
       -> unterschiedliche Ergebnisse, I real als Information wirksam)
INVARIANTE: bit=1 ⟺ (status==target_status ∧ transition_erfolgt=True) — Zustandsübereinstimmung
            allein (ohne echte Transition in diesem Schritt) reicht NICHT für COMMIT
```

```
BAUSTEIN: zti2_waitblock (ZTI-II-Kette für minimal_waitblock.py, vier unabhängige Bits)
AUSLÖSER: c — dieselbe Invariante wie bei den übrigen fünf ZTI-II-Ketten, hier erstmals auf
          WaitBlock anwendbar, weil target_status als echtes I existiert
BELEG: src/03_kern-engine/ZTI-II/zti2_waitblock_smoke.py (neu), 6/6 Testfälle, exit 0
INVARIANTE: bit_z_t=0 ⟹ target_status ungültig, sofortiger DROP ∧ bit_t_i=0 ⟹ unbekanntes
            Kommando, T lief nicht ∧ bit_i_ii=0 ⟹ Zustand ≠ Ziel, I lief nicht ∧
            bit_ii_commit=0 ⟹ Spurious-Wakeup (kein echter Übergang), RESET trotz zufällig
            passendem Zustand ∧ COMMIT nur bei allen vier Bits=1
```

GELTUNG: Betrifft ausschließlich `minimal_waitblock.py`. `waitblock_smoke.py` bleibt
unverändert, sein `I=OFFEN`-Status wird nicht rückwirkend als geschlossen umdeklariert —
zwei verschiedene Implementierungen desselben Mechanismus, zwei getrennte, ehrliche Befunde.
Keine Hardware-A/B/C-Ebene für WaitBlock in diesem Schritt — kein belegter Auslöser dafür.

## HARDWARE-BEWEISSCHICHT — VIERTER MECHANISMUS: Object (2026-09-21, real ausgeführt, ein
echter Bug gefunden und behoben — 300 statt ≥1000 Vektoren, Wertebereich erweitert)

```
BAUSTEIN: hardware_beweis_object (A/B/C-Beweisschicht für Object-Handle-Validierung)
AUSLÖSER: c — dieselbe Invariante wie bei Dispatch/Hash-Lookup/Queue-SELECT, hier auf
          Slot+Generation-Validierung (mechanisms/object_manager.py::_verify_handle_locked)
          angewendet
BELEG: src/03_kern-engine/hardware_beweis_object.py (neu), exit 0
       (selbst ausgeführt 2026-09-21: Beweis A bestanden — String "OBJ-3-2" vs. (3,2)-Tupel
       vs. {"slot":3,"gen":2}-Dict liefern identisches F_formal-Ergebnis, für gültiges
       Handle, stale Generation und nicht belegten Slot; Beweis B bestanden — 1080
       deterministische Vektoren (3 Slot/Generation-Konfigurationen), 0 Abweichungen RTL
       vs. F_formal; Beweis C -> OFFEN)
INVARIANTE: canon(x)=canon(y) ⟹ F_formal(x,·)=F_formal(y,·) (Beweis A) ∧
            ∀v ∈ Vektormenge: RTL.takt_schritt(v) == F_formal(v) (Beweis B) ∧
            F_formal() liest nur belegte_slots/generationen, kein Zugriff auf echte
            Nutzdaten, kein Seiteneffekt
GELTUNG: Ausschließlich die Handle-Validierung (_verify_handle_locked-Äquivalent). Register/
Write/AddRef/Deref (die eigentlichen T-Operationen) sind NICHT Teil dieser Beweisschicht —
reine Prüf-/Klassifikationslogik, analog zur Trennung bei Queue (SELECT vs. POST).
```

**Vier Mechanismen jetzt mit vollständiger Hardware-A/B/C-Ebene:** Index-Dispatch,
IPC-Hash-Lookup, Queue-SELECT, Object. Alle vier real, alle exit 0, in drei von vier Fällen
wurde während der Implementierung ein echter Bug gefunden und dokumentiert (nicht
verschwiegen): Windows-Pfadtrenner (Capability), Vektorzahl zu gering (Queue-SELECT,
Object). Offen: Queue-POST, WaitBlock (waitblock_smoke.py-Variante), IPC/Capability,
ProcessHost (eigene Klasse) — kein Hardware-A/B/C.

`ABCD/`, `ZTI-II/`, `legacy/`, `mechanisms/` unverändert. Bestehender Mechanismus
(`ABCD/abcd_dispatch_smoke.py`, `ZTI-II/zti2_dispatch_smoke.py`) nicht angetastet — die
Hardware-Beweisschicht ist ein zusätzlicher, unabhängiger Nachweis oberhalb, keine
Modifikation der bestehenden Bausteine.
