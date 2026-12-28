# Referenz-Pipeline → ZTIS (reine Zuordnung, keine neue Funktionalität)

Gegeben: `read_file / process_data / write_file / calculate_hash / get_last_logged_hash / log_to_csv`
plus `BASE_DIR` und ein `main()`, das sie verkettet. ZTIS bezeichnet hier **ein einziges Objekt**:
Zustand, Transformation, Information und Syncpunkt sind Rollen desselben Ablaufs.
Bezug: die bewiesene Fassung ist `historical_backup/src/02_pipeline-tools/pipeline.py` (BASELINE-1).

Die frühere Beschreibung als „ZTI-5“ mit separaten Phasen `Integration` und `Interferenz`
wird korrigiert: Beide sind Wirkungen innerhalb des Syncpunkts S. Das Gate ist die binäre
Entscheidung; die innere Operation bleibt ein vollständiges 3+1-Objekt.

---

## 1. ZUSTAND (Z)

| Codeobjekt | gehört zu |
|---|---|
| `BASE_DIR`, `filepath`/`input_file`, `output_file`, `log_file` (als Pfade) | Z₀ — Adressierung |
| Eingabedatei auf Platte (Bytes) | Z₀ — externer Ausgangszustand |
| vorhandene Logdatei mit N Zeilen | Z₀ — externer Ausgangszustand (Gedächtnis) |
| `data` (dekodierter String) | Z₁ |
| `result` (verarbeiteter String) | Z₂ (Speicher) |
| `output_file` als **geschriebener Inhalt** | Z₂ (Platte) |
| `result_hash` | Z₂ (Speicher) |
| `last_hash` (letzter protokollierter Hash) | in Z₃ aus Z₀ gelesen |
| `log_entry` (dict) | Z₃ — konstruiert |
| Zustand der Log-Datei nach dem Lauf | Z₃ |

**Zustandsübergang:**

```
Z0  (Pfade + Eingabedatei + Logdatei[N])
 └─ read_file ─────────────►
Z1  (Z0 + data)
 └─ process_data / write_file / calculate_hash ─────────────►
Z2  (Z1 + result + output_file=result + result_hash)
 └─ get_last_logged_hash / Vergleich / log_to_csv|Skip ─────────────►
Z3  (Z2 + last_hash gelesen ; Logdatei[N]  ODER  Logdatei[N+1])
```

Vier Zustände, drei Übergänge.

---

## 2. TRANSFORMATION (T) — T: Zᵢ → Zᵢ₊₁

| Operation | Übergang | tatsächlich ausgeführt |
|---|---|---|
| `read_file()` | **T₀: Z₀ → Z₁** | `open(r)` → `f.read()` → utf-8-Dekodierung → `data`. Kein externer Seiteneffekt. |
| `process_data()` | Teil **T₁: Z₁ → Z₂** | `data → result` via `.strip().upper()`. Rein; deterministisch *bei fixierter Unicode-DB* (`.upper()`-Sternchen). |
| `write_file()` | Teil **T₁: Z₁ → Z₂** | `result` → `output_file` (Platte, **überschreibt**). Kein Rückgabewert. |
| `calculate_hash()` | Teil **T₁: Z₁ → Z₂** | `result → result_hash` = `sha256(result.encode("utf-8")).hexdigest()`. Rein. |
| `get_last_logged_hash()` | **T₂a: Z₂ → (Vorbereitung Z₃)** | `log_file` (Platte) → letzte Zeile → `sha256_hash`-Feld, **oder `None`** (Datei fehlt / leer / Exception beim Lesen). |
| `log_to_csv()` | **T₂b: → Z₃** (nur Export-Zweig) | `log_entry` → `log_file` (angehängt); Header nur wenn Datei neu. |

---

## 3. INFORMATION (I)

| Information | Bedeutung im Code |
|---|---|
| `data` | Information *im Eingang* — Dateiinhalt nach Dekodierung |
| `result` | `result = process_data(data)` — Information *nach* der Transformation |
| `result_hash` | `result_hash = SHA256(result)` — **Information über das erzeugte Ergebnis**. Kein Beweis funktionaler Gleichheit zweier Programme; nur ein Fingerabdruck des Ergebnis-Strings. |
| `last_hash` | Information *aus dem Gedächtnis* — Fingerabdruck des letzten protokollierten Ergebnisses; `None` = „kein vorheriger Stand bekannt" |
| `timestamp_str` | `datetime.now().strftime(...)` — Information über den *Zeitpunkt*. **Nicht** Teil von `result_hash` → nicht Teil der Reproduzierbarkeits-Aussage. |
| `log_entry` | strukturiertes Bündel: `input_file, input_data(=data), output_file, processed_data(=result), sha256_hash(=result_hash), status, timestamp` |
| `status` | im gegebenen Code fest `"SUCCESS"` — Information über den Ausgang |

`result_hash` ist die Information, die die **Syncpunkt-/Gate-Entscheidung** steuert
(`if last_hash == result_hash`).

---

## 4. SYNCPUNKT (S / Delta / Gate)

`main()` bindet Zustände, Transformationen und Informationen zu **einem** ausführbaren ZTIS-Objekt:

```
INPUT
  ↓  read_file            Z0 → Z1   (data)
  ↓  process_data         Z1 → Z2   (result)
  ↓  write_file                     (output_file := result, auf Platte)
  ↓  calculate_hash                 (result_hash)
  ↓  get_last_logged_hash Z2 → …    (last_hash)
  ↓
IF last_hash == result_hash
  ├── Skip                          Z3: log_file[N]     (unverändert)
  └── log_to_csv                    Z3: log_file[N+1]   (eine Zeile mehr)
```

Der **Syncpunkt/Gate** ist die Stelle, an der Information (`result_hash` vs. `last_hash`)
entscheidet, ob der Zustand gebunden wird:

- gleicher Hash → **Skip**; der bereits gebundene Zustand bleibt bestehen;
- anderer Hash → **Export**; der neue Zustand wird ins Log gebunden;
- `CORRUPT` → **Interferenz** innerhalb von S; das beschädigte Log wird gesichert und neu begonnen.

„Integration“ bezeichnet dabei die erfolgreiche Bindung, „Interferenz“ die validierende
Störung/Reaktion. Keine von beiden ist eine zusätzliche Säule neben Z, T, I und S.

---

## 5. STÖRFÄLLE INNERHALB VON S — nur was der gegebene Code tatsächlich behandelt

| Störung | Reaktion im Code |
|---|---|
| Logdatei existiert nicht | `get_last_logged_hash` → `None` |
| Logdatei nicht lesbar / kaputt | `except Exception: return None` |
| noch kein vorheriger Hash (leere Zeilen) | `None` |
| `last_hash == result_hash` | **`S → Skip`** |
| `last_hash != result_hash` (inkl. `last_hash is None`) | **`S → Export`** (`log_to_csv`) |
| Fehler in `read_file` / `write_file` (fehlt, Rechte, Encoding, Disk voll) | **Störfall innerhalb von S → Exception** — außerhalb von `get_last_logged_hash` **nicht abgefangen** |

**Nicht behauptbar (Ehrlichkeits-Grenze):** `get_last_logged_hash` **vermengt** „Log kaputt" und
„kein vorheriger Hash" — beide → `None` → Export → `log_to_csv` hängt an die **kaputte** Datei an
(Fehlermuster 2 aus `roman_code_review_instructions.md`). Der gegebene Code unterscheidet die beiden
Störungen **nicht**. Die bewiesene `pipeline.py` unterscheidet sie (`"CORRUPT"`), dieser Code nicht.

---

## Gesamte kleinste ZTIS-Instanz

```
Z  ──T──►  I  ──S/Gate──►  Z'  ──Rückkopplung──►  Skip / Export / Exception
```

- **Z**: Eingabedatei-Bytes, `output_file`, `log_file` mit `last_hash`, Pfade
- **T**: `read_file → process_data → write_file → calculate_hash → get_last_logged_hash`
- **I**: `data, result, result_hash, last_hash, timestamp_str, log_entry, status`
- **S / Syncpunkt**: `main()` verdrahtet sie; Gate auf `result_hash == last_hash`
- **Z'**: `output_file` = `result` auf Platte; `log_file` unverändert (Skip) oder +1 Zeile (Export)
- **S-Wirkung**: `Skip | Export | Exception`

`read_file()` ist hier **nicht** eine vollständige ZTI-5, sondern der **erste lokale Operator T₀**
innerhalb der gesamten Kette. (Auf seiner eigenen Ebene hat es wieder eine ZTI-Form — gleiches
Frameset, andere Ebene, nicht vermischen.)

---

## Zu erhaltende Unterscheidung

| ZTI-5 | Hash / Testresultat |
|---|---|
| **Beschreibung der ZTIS-Einheit** — Zustand, Operation, Information und Bindung | **prüfbare Invariante innerhalb einer festgelegten Vergleichsdomäne** |
| klassifiziert **nicht** „sind zwei Pipelines dieselbe" | `result_hash` trennt **Ergebnis-Strings**: `hash(a)==hash(b) ⟺ a==b` (modulo Kollisionsresistenz) |
| — | trennt **nicht** „die zwei Programme berechnen dieselbe Funktion" (unentscheidbar) |

**Vergleichsdomäne fest und schmal:** gleicher Ausgabe-String ⟺ gleicher Hash. Nichts Stärkeres.

## Was sich aus dem Code + den Prüfungen ergibt — und was nicht

- `result = process_data(data)` deterministisch *bei fixierter Python-/Unicode-Version*.
- `result_hash` trennt Ausgabe-Strings unter Kollisionsresistenz.
- „Genau ein Log-Eintrag pro distinktem Hash" gilt **nur bei wohlgeformter Logdatei** — bei kaputter Datei greift die dokumentierte S-Reaktion.
- Keine Aussage, dass diese Pipeline „korrekt" ist — nur, dass dieser ZTIS-Ablauf und seine Invarianten sich wie nachgewiesen verhalten.
- `read_file` / `write_file`-Fehler sind unbehandelt → die Pipeline ist nicht robust gegen fehlende Eingabe oder nicht schreibbare Ausgabe; diese Fälle werden zu `Exception`.
