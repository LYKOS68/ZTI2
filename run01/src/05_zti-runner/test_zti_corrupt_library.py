#!/usr/bin/env python3
"""
test_zti_corrupt_library.py — Ergaenzender Störfall-Testfall:
  Bibliotheksdatei EXISTIERT und ist lesbar (Dateisystem-Ebene), aber ihr Inhalt ist
  nicht als UTF-8 dekodierbar (Inhalts-Ebene). Bisher deckte test_zti_runner.py nur
  "Datei fehlt komplett" ab (FileNotFoundError) - das ist ein anderer Fehlerursprung
  als "Datei da, aber Inhalt kaputt" (UnicodeDecodeError). Beide muessen als STOERFALL
  zum selben Ergebnis fuehren (CLEAN, konsistent), duerfen aber nicht verwechselt werden
  (vgl. Bug-Muster 2 aus roman_code_review_instructions.md).

Erzeugt das maschinenlesbare Beweisprotokoll: 16-zti_corrupt_library.json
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
    stoff = b"".join(Path(p).read_bytes() for p in pfade)
    return hashlib.sha256(stoff).hexdigest()


def run_corrupt_library_proof():
    print("==============================================================")
    print("   STÖRFALL-ERGÄNZUNG: LESBARE, ABER INHALTLICH KAPUTTE DATEI ")
    print("==============================================================")

    # Datei existiert, ist aber KEIN gueltiges UTF-8 (harte Byte-Sequenz).
    with tempfile.NamedTemporaryFile("wb", delete=False) as tf:
        tf.write(b"Fakt 1: gueltige Zeile.\n")
        tf.write(b"\xff\xfe\x00\xff kaputte Bytes mitten in der Bibliothek\n")
        lib_path = tf.name

    t_clock = [0.0]
    loop = ChronoLoop(interval_sec=1.0, now_fn=lambda: t_clock[0])
    protokoll = []

    try:
        t_clock[0] += 1.5
        res = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt X",
            bedarf="X",
        )
        protokoll.append({"test": "1_KORRUPTE_DATEI_VORHANDEN", "data": res})

        print(f"  * Fall:          {res['fall']} (Erwartet: STOERFALL)")
        print(f"  * Bit:           {res['bit']} (Erwartet: 0)")
        print(f"  * Fehler:        {res.get('fehler')}")
        print(f"  * Status Z1:     {res['z1']['loop_status']} (Erwartet: CLEAN)")
        print(f"  * Konsistent Z1: {res['z1']['loop_konsistent']} (Erwartet: True)")

        assert res["fall"] == "STOERFALL"
        assert res["bit"] == 0
        assert "dekodierbar" in (res.get("fehler") or ""), \
            "Fehlermeldung muss auf Dekodier-/Inhaltsfehler hinweisen, nicht auf 'nicht gefunden'"
        assert "nicht gefunden" not in (res.get("fehler") or ""), \
            "Korrupte-Inhalt-Fall darf nicht mit fehlender Datei verwechselt werden"
        assert res["z1"]["loop_status"] == "CLEAN"
        assert res["z1"]["loop_konsistent"] == True
        print("  ✔ BESTANDEN: Inhaltlich kaputte (aber vorhandene) Datei wird als eigener")
        print("    STOERFALL erkannt (Dekodierfehler), nicht mit 'Datei fehlt' verwechselt,")
        print("    und der Zustand heilt sauber zu CLEAN.")

        beweis_datei = str(SRC_DIR / "03_kern-engine" / "BEWEIS" / "16-zti_corrupt_library.json")
        with open(beweis_datei, "w", encoding="utf-8") as bf:
            json.dump({
                "beweisstueck": "16-zti_corrupt_library",
                "ziel": "Lesbare, inhaltlich korrupte Bibliotheksdatei wird von 'Datei fehlt' "
                        "unterschieden und dennoch sauber als STOERFALL geheilt.",
                "invariante": "Datei vorhanden + nicht UTF-8-dekodierbar => eigener Fehlertext "
                               "('dekodierbar'), state.status == CLEAN, state.konsistent() == True",
                "ergebnis": "BESTANDEN",
                "code_hash": _code_hash(
                    str(SRC_DIR / "03_kern-engine" / "engine.py"),
                    str(SRC_DIR / "04_chrono-loop" / "loop.py"),
                    str(BASE_DIR / "zti_runner.py"),
                ),
                "protokoll": protokoll,
            }, bf, indent=2, ensure_ascii=False)

        print(f"\n-> Vollständiges JSON-Beweisprotokoll gespeichert in: {beweis_datei}")
        print("\n==============================================================")
        print("   16-ZTI_CORRUPT_LIBRARY VOLLSTÄNDIG BESTÄTIGT & BESTANDEN!  ")
        print("==============================================================")

    finally:
        if os.path.exists(lib_path):
            os.remove(lib_path)


if __name__ == "__main__":
    run_corrupt_library_proof()
