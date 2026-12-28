#!/usr/bin/env python3
"""
test_zti_runner.py — Formale Prüfung der 3 Fälle:
  1. LEERLAUF  -> Bit 0, Byte-Gleichheit (lib_hash_nach == lib_hash_vor)
  2. SCHREIBEN -> Bit 1, monotones Wachstum (lib_len_nach > lib_len_vor)
  3. STÖRFALL  -> Reset / Fehlernachweis, Zustand heilt zu CLEAN

Erzeugt ein vollständiges JSON-Protokoll der Zustandsübergänge Z0 -> Z1.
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


def run_tests():
    print("==============================================================")
    print("      ZTI-RUNNER PRÜFUNG (3 FÄLLE: LEERLAUF / SCHREIBEN / STÖRFALL)")
    print("==============================================================")

    # Test-Bibliothek aufsetzen
    with tempfile.NamedTemporaryFile("w+", delete=False, encoding="utf-8") as tf:
        tf.write("Fakt 1: ZTI definiert den Prozess.\nFakt 2: Invariante erzwingt Formstabilität.\n")
        lib_path = tf.name

    t_clock = [0.0]
    loop = ChronoLoop(interval_sec=1.0, now_fn=lambda: t_clock[0])
    protokoll = []

    try:
        # -------------------------------------------------------------
        # FALL 1: LEERLAUF (Wiederholung / Kein neues Wissen)
        # -------------------------------------------------------------
        print("\n[FALL 1] Teste LEERLAUF (Duplikat / Unverändertes Gate)")
        # Neuer Fakt existiert bereits ("Fakt 1..."), Modell liefert ein Echo
        res_leerlauf = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 1: ZTI definiert den Prozess.",
            bedarf="ZTI Prozess",
            relevanz="",
            modell_fn=lambda p: "Fakt 1: ZTI definiert den Prozess."  # Reines Echo -> Gate weist ab
        )
        protokoll.append({"test": "1_LEERLAUF", "data": res_leerlauf})
        
        print(f"  * Bit:           {res_leerlauf['bit']} (Erwartet: 0)")
        print(f"  * Hash Z0 == Z1: {res_leerlauf['z0']['lib_hash'] == res_leerlauf['z1']['lib_hash']} (Byte-Gleichheit)")
        print(f"  * Status Z1:     {res_leerlauf['z1']['loop_status']}")
        assert res_leerlauf["bit"] == 0, "Bit muss 0 sein bei Leerlauf"
        assert res_leerlauf["pass"] == True, "Byte-Gleichheit verletzt!"
        print("  ✔ FALL 1 BESTANDEN: Bit 0 = Byte-Gleichheit der Bibliothek.")

        # -------------------------------------------------------------
        # FALL 2: SCHREIBEN (Gültige Synthese / Monotones Wachstum)
        # -------------------------------------------------------------
        print("\n[FALL 2] Teste SCHREIBEN (Valide Ableitung -> Bit 1)")
        t_clock[0] += 1.5 # Zeitintervall vorspulen
        
        # Valide Synthese aus Herkunft-Wörtern:
        # Herkunft hat: "Fakt 1: ZTI definiert den Prozess.", "Fakt 2: Invariante erzwingt Formstabilität."
        res_schreiben = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 3: Neuer Input.",
            bedarf="ZTI Invariante",
            relevanz="",
            modell_fn=lambda p: "Invariante definiert den Prozess" # Valide Synthese aus Herkunft
        )
        protokoll.append({"test": "2_SCHREIBEN", "data": res_schreiben})

        print(f"  * Bit:           {res_schreiben['bit']} (Erwartet: 1)")
        print(f"  * Zeilen Z0->Z1: {res_schreiben['z0']['lib_len']} -> {res_schreiben['z1']['lib_len']} (Wachstum)")
        print(f"  * Status Z1:     {res_schreiben['z1']['loop_status']}")
        assert res_schreiben["bit"] == 1, "Bit muss 1 sein bei erfolgreichem Schreiben"
        assert res_schreiben["pass"] == True, "Monotones Wachstum verletzt!"
        print("  ✔ FALL 2 BESTANDEN: Bit 1 = Monotones Wachstum & Z1 aktualisiert.")

        # -------------------------------------------------------------
        # FALL 3: STÖRFALL (Defekte Datei / Interferenz -> Reset)
        # -------------------------------------------------------------
        print("\n[FALL 3] Teste STÖRFALL (Nicht existierende Datei -> Charlie Reset)")
        t_clock[0] += 1.5
        
        res_stoerfall = zti_step(
            datei_pfad="/tmp/nicht_existierende_datei_zti_test_99.txt",
            loop=loop,
            neuer_fakt="Fakt X",
            bedarf="X"
        )
        protokoll.append({"test": "3_STOERFALL", "data": res_stoerfall})

        print(f"  * Bit:           {res_stoerfall['bit']} (Erwartet: 0)")
        print(f"  * Fehler:        {res_stoerfall.get('fehler')}")
        print(f"  * Status Z1:     {res_stoerfall['z1']['loop_status']} (Erwartet: CLEAN)")
        print(f"  * Konsistent Z1: {res_stoerfall['z1']['loop_konsistent']} (Erwartet: True)")
        assert res_stoerfall["bit"] == 0
        assert res_stoerfall["z1"]["loop_status"] == "CLEAN"
        assert res_stoerfall["z1"]["loop_konsistent"] == True
        print("  ✔ FALL 3 BESTANDEN: Störfall sauber abgefangen & Zustand geheilt.")

        # -------------------------------------------------------------
        # FALL 4: NEUER FAKT, ABER TÜRSTEHER LEHNT ABLEITUNG AB
        # (Lücke aus dem 2026-09-05-Befund: bit=0 UND Bibliothek verändert sich
        #  trotzdem, weil kern_1 den Rohfakt unabhängig vom Rückschreibungs-Gate
        #  speichert. Vor dem Fix hätte "pass" hier fälschlich False behauptet.)
        # -------------------------------------------------------------
        print("\n[FALL 4] Teste NEUER FAKT + abgelehnte Ableitung (Bit 0, Bibliothek waechst trotzdem)")
        t_clock[0] += 1.5

        res_neu_abgelehnt = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 4: Ein komplett neuer, noch nie gesehener Fakt.",
            bedarf="Fakt",
            relevanz="",
            modell_fn=lambda p: "Voellig woanders hergeholte Woerter ohne Bezug"  # Gate lehnt ab
        )
        protokoll.append({"test": "4_NEUER_FAKT_ABGELEHNTE_ABLEITUNG", "data": res_neu_abgelehnt})

        print(f"  * Bit:                 {res_neu_abgelehnt['bit']} (Erwartet: 0)")
        print(f"  * Rohfakt gespeichert: {res_neu_abgelehnt['t']['rohfakt_gespeichert']} (Erwartet: True)")
        print(f"  * Zeilen Z0->Z1:       {res_neu_abgelehnt['z0']['lib_len']} -> {res_neu_abgelehnt['z1']['lib_len']} (Wachstum trotz Bit 0)")
        print(f"  * pass:                {res_neu_abgelehnt['pass']} (Erwartet: True)")
        assert res_neu_abgelehnt["bit"] == 0, "Bit muss 0 sein (Ableitung wurde abgelehnt)"
        assert res_neu_abgelehnt["t"]["rohfakt_gespeichert"] == True, "Rohfakt haette gespeichert werden muessen"
        assert res_neu_abgelehnt["z1"]["lib_len"] > res_neu_abgelehnt["z0"]["lib_len"], "Bibliothek haette trotz Bit 0 wachsen muessen"
        assert res_neu_abgelehnt["pass"] == True, "Praezisierte Pruefbedingung haette dies als bestanden werten muessen"
        print("  ✔ FALL 4 BESTANDEN: Bit 0 UND Bibliothekswachstum korrekt gleichzeitig erkannt.")

        # Protokoll auf Platte schreiben
        protokoll_datei = str(SRC_DIR / "03_kern-engine" / "BEWEIS" / "08-zti_runner_integration.json")
        with open(protokoll_datei, "w", encoding="utf-8") as pf:
            json.dump({
                "beweisstueck": "zti_runner_integration",
                "kette": "Z0 -> T -> I -> S/Delta -> Z1",
                "faelle_geprueft": ["LEERLAUF", "SCHREIBEN", "STOERFALL", "NEUER_FAKT_ABGELEHNTE_ABLEITUNG"],
                "ergebnis": "BESTANDEN",
                "code_hash": _code_hash(
                    str(SRC_DIR / "03_kern-engine" / "engine.py"),
                    str(SRC_DIR / "04_chrono-loop" / "loop.py"),
                    str(BASE_DIR / "zti_runner.py"),
                ),
                "protokoll": protokoll
            }, pf, indent=2, ensure_ascii=False)
            
        print(f"\n-> Vollständiges JSON-Protokoll gespeichert in: {protokoll_datei}")
        print("\n==============================================================")
        print("   SCHRITT-DEFINITION VOLLSTÄNDIG BESTÄTIGT UND BESTANDEN!   ")
        print("==============================================================")

    finally:
        if os.path.exists(lib_path):
            os.remove(lib_path)

if __name__ == "__main__":
    run_tests()
