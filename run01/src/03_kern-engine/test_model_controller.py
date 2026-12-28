#!/usr/bin/env python3
"""test_model_controller.py - Nachweis Slice 1 (Controller+Handles, stub/ollama).

Prueft: register/get/has, unbekannt->Fehler, duplikat->Fehler, Reihenfolge,
primaer, init-idempotent, wrap-statt-loeschen (Identitaet mit Bestand),
stub-Verhalten ohne Netz. Ollama-Handle wird nur aufgeloest, nie aufgerufen
(kein Netz im Test). Schreibt keine BEWEIS-Dateien.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine import stub_modell
from model_controller import (
    ModellController,
    OllamaHandle,
    StubHandle,
    init_modell_controller,
    reset_modell_controller,
)


def frisch():
    reset_modell_controller()
    return ModellController()


def main():
    print("[1/8] register + get + has ...")
    c = frisch()
    c.register(StubHandle())
    assert c.has_handle("stub") and not c.has_handle("ollama")
    assert c.get_handle("stub").get_id() == "stub"
    print("        ok")

    print("[2/8] unbekannt -> KeyError (laut, nie None) ...")
    try:
        c.get_handle("banane")
        raise AssertionError("haette werfen muessen")
    except KeyError:
        print("        ok")

    print("[3/8] duplikat -> ValueError ...")
    try:
        c.register(StubHandle())
        raise AssertionError("haette werfen muessen")
    except ValueError:
        print("        ok")

    print("[4/8] Reihenfolge + primaer ...")
    c.register(OllamaHandle())
    assert c.ids() == ["stub", "ollama"], c.ids()
    assert c.primaer().get_id() == "stub"
    print("        ok")

    print("[5/8] init idempotent (Composition Root) ...")
    r1 = init_modell_controller()
    r2 = init_modell_controller()
    assert r1 is r2 and r1.ids() == ["stub", "ollama"]
    print("        ok")

    print("[6/8] wrap-statt-loeschen (Identitaet mit Bestand) ...")
    assert r1.get_handle("stub").resolve() is stub_modell
    print("        ok")

    print("[7/8] stub-Verhalten ohne Netz ...")
    fn = r1.get_handle("stub").resolve()
    assert fn("a\nb") == stub_modell("a\nb") and fn("") != fn("a")
    print("        ok")

    print("[8/8] ollama-Handle aufloesbar ohne Netz ...")
    ofn = r1.get_handle("ollama").resolve()
    assert callable(ofn)
    print("        ok")

    reset_modell_controller()
    print("BESTANDEN: 8/8 Controller+Handle-Nachweise.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
