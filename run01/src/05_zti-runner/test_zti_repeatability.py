#!/usr/bin/env python3
"""
test_zti_repeatability.py — Nachweis der ZTI-Wiederholbarkeit & Idempotenz:
  1. REPRODUZIERBARKEIT:
     Zwei unabhängige Läufe A und B ausgehend vom identischen Ausgangszustand Z0
     und identischer Eingabe müssen exakt denselben Zielzustand Z1 erzeugen:
     Z1_A[lib_hash] == Z1_B[lib_hash] und Bit_A == Bit_B == 1.

  2. IDEMPOTENZ DER KETTE (Wiederholung auf Folgezustand Z1):
     Wird dieselbe Eingabe auf Z1 erneut ausgeführt, MUSS das Gate Bit 0 liefern,
     keine weiteren Bytes schreiben und Z2 == Z1 (Byte-Gleichheit) garantieren.

Erzeugt das maschinenlesbare Beweisprotokoll: 10-zti_repeatability.json
"""

import sys
import os
import json
import tempfile
import hashlib
from pathlib import Path

# Module einbinden
BASE_DIR = Path(__file__).resolve().parent
p = BASE_DIR
while p != p.parent:
    if (p / "src").exists() or (p / "01_spezifikationen").exists():
        PROJECT_ROOT = p
        break
    p = p.parent
else:
    PROJECT_ROOT = BASE_DIR.parent.parent

SRC_DIR = PROJECT_ROOT / "src"

sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(SRC_DIR / "03_kern-engine"))
sys.path.insert(0, str(SRC_DIR / "04_chrono-loop"))

from zti_runner import zti_step
from loop import ChronoLoop


def _code_hash(*pfade):
    """sha256 ueber den Byteinhalt der uebergebenen Dateien - bindet ein BEWEIS-Protokoll
    an den tatsaechlich geprueften Code-Stand (statt an eine reine Behauptung)."""
    stoff = b"".join(Path(p).read_bytes() for p in pfade)
    return hashlib.sha256(stoff).hexdigest()


def run_repeatability_proof():
    print("==============================================================")
    print("      ZTI-WIEDERHOLBARKEITS- & REPRODUZIERBARKEITS-NACHWEIS   ")
    print("==============================================================")

    init_text = "Fakt 1: ZTI definiert den Prozess.\nFakt 2: Invariante erzwingt Formstabilität.\n"
    fakt_input = "Fakt 3: Neuer Input."
    bedarf = "ZTI Invariante"
    modell_synthese = lambda p: "Invariante definiert den Prozess"

    protokoll = []

    # -----------------------------------------------------------------
    # TEIL 1: Unabhängige Reproduzierbarkeit (Lauf A vs. Lauf B ab Z0)
    # -----------------------------------------------------------------
    print("\n[TEIL 1] Prüfung: Unabhängige Läufe A und B ab identischem Z0")
    
    # Setup Lauf A
    with tempfile.NamedTemporaryFile("w+", delete=False, encoding="utf-8") as tf_a:
        tf_a.write(init_text)
        path_a = tf_a.name

    # Setup Lauf B (identischer Inhalt Z0)
    with tempfile.NamedTemporaryFile("w+", delete=False, encoding="utf-8") as tf_b:
        tf_b.write(init_text)
        path_b = tf_b.name

    try:
        loop_a = ChronoLoop(interval_sec=1.0, now_fn=lambda: 1.5)
        loop_b = ChronoLoop(interval_sec=1.0, now_fn=lambda: 1.5)

        res_a = zti_step(path_a, loop_a, fakt_input, bedarf, "", modell_synthese)
        res_b = zti_step(path_b, loop_b, fakt_input, bedarf, "", modell_synthese)

        print(f"  * Lauf A Z0-Hash: {res_a['z0']['lib_hash']}")
        print(f"  * Lauf B Z0-Hash: {res_b['z0']['lib_hash']}")
        assert res_a['z0']['lib_hash'] == res_b['z0']['lib_hash'], "Z0 von A und B müssen identisch sein"

        print(f"  * Lauf A Bit:     {res_a['bit']} | Lauf B Bit: {res_b['bit']}")
        assert res_a['bit'] == res_b['bit'] == 1, "Beide Läufe müssen Bit 1 liefern"

        print(f"  * Lauf A Z1-Hash: {res_a['z1']['lib_hash']}")
        print(f"  * Lauf B Z1-Hash: {res_b['z1']['lib_hash']}")
        assert res_a['z1']['lib_hash'] == res_b['z1']['lib_hash'], "Z1-Hashes müssen bitgenau übereinstimmen!"

        repro_pass = (res_a['z1']['lib_hash'] == res_b['z1']['lib_hash'])
        print("  ✔ TEIL 1 BESTANDEN: Z1 ist 100% deterministisch reproduzierbar.")
        
        protokoll.append({
            "test": "1_REPRODUZIERBARKEIT_A_B",
            "lauf_a": res_a,
            "lauf_b": res_b,
            "hash_gleichheit": repro_pass
        })

        # -----------------------------------------------------------------
        # TEIL 2: Idempotenz der Folgekette (Wiederholter Lauf auf Z1)
        # -----------------------------------------------------------------
        print("\n[TEIL 2] Prüfung: Wiederholter Durchlauf auf Z1 (Idempotenz)")
        # Wir führen auf dem bereits aktualisierten path_a exakt dieselbe Operation erneut aus
        loop_a_next = ChronoLoop(interval_sec=1.0, now_fn=lambda: 3.0)
        res_a_repeat = zti_step(path_a, loop_a_next, fakt_input, bedarf, "", modell_synthese)

        print(f"  * Ausgangszustand Z1-Hash: {res_a_repeat['z0']['lib_hash']}")
        print(f"  * Folge-Gate Bit:          {res_a_repeat['bit']} (Erwartet: 0)")
        print(f"  * Endzustand Z2-Hash:      {res_a_repeat['z1']['lib_hash']}")
        print(f"  * Grund Gate:              {res_a_repeat['i']['rueckschreibung'].get('grund')}")
        
        assert res_a_repeat['bit'] == 0, "Wiederholung muss Bit 0 liefern"
        assert res_a_repeat['z0']['lib_hash'] == res_a_repeat['z1']['lib_hash'], "Z2 muss byte-identisch zu Z1 sein!"
        
        idemp_pass = (res_a_repeat['z0']['lib_hash'] == res_a_repeat['z1']['lib_hash'] and res_a_repeat['bit'] == 0)
        print("  ✔ TEIL 2 BESTANDEN: Wiederholung auf Z1 ist strikt idempotent (Z2 == Z1).")

        protokoll.append({
            "test": "2_IDEMPOTENZ_WIEDERHOLUNG_Z1",
            "lauf_repeat": res_a_repeat,
            "idempotenz_pass": idemp_pass
        })

        # -----------------------------------------------------------------
        # 3. Beweis-Datei 10-zti_repeatability.json schreiben
        # -----------------------------------------------------------------
        beweis_datei = str(SRC_DIR / "03_kern-engine" / "BEWEIS" / "10-zti_repeatability.json")
        with open(beweis_datei, "w", encoding="utf-8") as bf:
            json.dump({
                "beweisstueck": "10-zti_repeatability",
                "ziel": "Deterministische Wiederholbarkeit und Idempotenz der ZTI-Kette",
                "invariante_repro": "Z0_A == Z0_B => Z1_A == Z1_B (deterministische Funktion)",
                "invariante_idemp": "Z1 + Input_dup => Bit 0, Z2 == Z1 (strikte Idempotenz)",
                "ergebnis": "BESTANDEN",
                "code_hash": _code_hash(
                    str(SRC_DIR / "03_kern-engine" / "engine.py"),
                    str(SRC_DIR / "04_chrono-loop" / "loop.py"),
                    str(BASE_DIR / "zti_runner.py"),
                ),
                "protokoll": protokoll
            }, bf, indent=2, ensure_ascii=False)

        print(f"\n-> Vollständiges JSON-Beweisprotokoll gespeichert in: {beweis_datei}")
        print("\n==============================================================")
        print("   10-ZTI_REPEATABILITY VOLLSTÄNDIG BESTÄTIGT & BESTANDEN!    ")
        print("==============================================================")

    finally:
        if os.path.exists(path_a): os.remove(path_a)
        if os.path.exists(path_b): os.remove(path_b)


if __name__ == "__main__":
    run_repeatability_proof()
