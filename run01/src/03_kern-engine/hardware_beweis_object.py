import sys

# --- Hardware-Beweisschicht (Stufe 2) fuer Object (MyOS myobject.c-Vertrag) ---
# Gleiche Methodik wie hardware_beweis_dispatch.py/hardware_beweis_ipc_hash_lookup.py/
# hardware_beweis_queue_select.py, hier auf den Handle-Validierungsmechanismus aus
# mechanisms/object_manager.py angewendet (_decode_handle + _verify_handle_locked).
# Bestehende object_manager.py wird NICHT veraendert - unabhaengige Beweisschicht.
#
# BEWEIS A: Repraesentationsinvarianz  canon(x)=canon(y) => J(x)=J(y)
# BEWEIS B: RTL(v) = F_formal(v) fuer >=1000 deterministische Testvektoren
# BEWEIS C: physische Hardware-Ausfuehrung — AUSDRUECKLICH OFFEN

def canon(x):
    """Kanonisiert drei Repraesentationen desselben Handles: String 'OBJ-slot-gen',
    (slot,gen)-Tupel, oder {'slot':.., 'gen':..}-Dict -> (slot, gen)."""
    if isinstance(x, tuple) and len(x) == 2:
        slot, gen = x
        if isinstance(slot, int) and isinstance(gen, int) and not isinstance(slot, bool) and not isinstance(gen, bool):
            return (slot, gen)
        return None
    if isinstance(x, str):
        teile = x.split("-")
        if len(teile) == 3 and teile[0] == "OBJ":
            try:
                return (int(teile[1]), int(teile[2]))
            except ValueError:
                return None
        return None
    if isinstance(x, dict) and set(x.keys()) == {"slot", "gen"}:
        slot, gen = x["slot"], x["gen"]
        if isinstance(slot, int) and isinstance(gen, int):
            return (slot, gen)
        return None
    return None


def F_formal(x, belegte_slots, generationen):
    """Formale Referenzfunktion: Handle -> Bit (1 = Slot belegt UND Generation stimmt).
    Reine Klassifikation, kein Zugriff auf Nutzdaten - 1:1 zum MyOS-Vertrag
    _verify_handle_locked (slot in _slots ∧ generation match)."""
    kanon = canon(x)
    if kanon is None:
        return 0
    slot, gen = kanon
    if slot not in belegte_slots:
        return 0
    return 1 if generationen.get(slot) == gen else 0


class RTLObjectModell:
    """Register-/Takt-Modell: pro Slot ein Belegt-Bit + Generation-Register
    (Hardware-Analogie: feste Slot-Tabelle, begrenzte Anzahl wie reale Objekttabellen)."""
    def __init__(self, max_slots=16):
        self.max_slots = max_slots
        self.reg_OCC = [0] * max_slots
        self.reg_GEN = [0] * max_slots
        self.reg_PHI = 0

    def lade(self, belegte_slots, generationen):
        for s in range(self.max_slots):
            if s in belegte_slots:
                self.reg_OCC[s] = 1
                self.reg_GEN[s] = generationen.get(s, 0)
            else:
                self.reg_OCC[s] = 0
                self.reg_GEN[s] = 0

    def takt_schritt(self, x):
        """Exakt EIN deterministischer Takt: Handle -> Slot-Register -> Bit."""
        self.reg_PHI = (self.reg_PHI + 1) & 0x3F
        kanon = canon(x)
        if kanon is None:
            return 0
        slot, gen = kanon
        if not (0 <= slot < self.max_slots):
            return 0
        if not self.reg_OCC[slot]:
            return 0
        return 1 if self.reg_GEN[slot] == gen else 0


def beweis_a_repraesentationsinvarianz():
    print("[BEWEIS A] Repraesentationsinvarianz: canon(x)=canon(y) => J(x)=J(y)")
    belegte_slots, generationen = {1, 3}, {1: 1, 3: 2}

    x1 = "OBJ-3-2"
    x2 = (3, 2)
    x3 = {"slot": 3, "gen": 2}
    assert canon(x1) == canon(x2) == canon(x3) == (3, 2)
    j1, j2, j3 = (F_formal(x1, belegte_slots, generationen),
                  F_formal(x2, belegte_slots, generationen),
                  F_formal(x3, belegte_slots, generationen))
    assert j1 == j2 == j3 == 1, f"j1={j1}, j2={j2}, j3={j3}"
    print(f"    -> OK: canon('OBJ-3-2')=canon((3,2))=canon({{'slot':3,'gen':2}})=(3,2), F_formal identisch: {j1}")

    # Stale Handle (Generation-Mismatch) in zwei Repraesentationen
    y1 = "OBJ-3-1"  # alte Generation
    y2 = (3, 1)
    assert canon(y1) == canon(y2) == (3, 1)
    jy1, jy2 = F_formal(y1, belegte_slots, generationen), F_formal(y2, belegte_slots, generationen)
    assert jy1 == jy2 == 0, f"jy1={jy1}, jy2={jy2}"
    print(f"    -> OK: canon('OBJ-3-1')=canon((3,1))=(3,1), F_formal identisch (Generation stale -> 0): {jy1}")

    # Zerstoerter Slot (nicht belegt)
    z1, z2 = "OBJ-9-1", (9, 1)
    assert canon(z1) == canon(z2) == (9, 1)
    jz1, jz2 = F_formal(z1, belegte_slots, generationen), F_formal(z2, belegte_slots, generationen)
    assert jz1 == jz2 == 0
    print(f"    -> OK: canon('OBJ-9-1')=canon((9,1))=(9,1), F_formal identisch (Slot nicht belegt -> 0): {jz1}")

    # Fehlerhafte Repraesentation
    fehler = {"slot": "drei", "gen": 2}
    assert canon(fehler) is None
    assert F_formal(fehler, belegte_slots, generationen) == 0
    print(f"    -> OK: fehlerhafte Repraesentation -> canon=None -> F_formal=0 (kein Crash)")


def erzeuge_deterministische_vektoren():
    konfigurationen = [
        ({1, 3}, {1: 1, 3: 2}),
        ({0, 2, 5, 7}, {0: 1, 2: 3, 5: 1, 7: 2}),
        ({1, 4, 6, 9, 11, 15}, {1: 2, 4: 1, 6: 5, 9: 1, 11: 3, 15: 1}),
    ]
    vektoren = []
    for belegte_slots, generationen in konfigurationen:
        for slot in range(-5, 40):
            for gen in range(0, 8):
                vektoren.append(((slot, gen), belegte_slots, generationen))
    return vektoren


def beweis_b_rtl_gleich_formal():
    print("[BEWEIS B] RTL(v) = F_formal(v) fuer alle deterministischen Testvektoren...")
    vektoren = erzeuge_deterministische_vektoren()
    assert len(vektoren) >= 1000, f"Nur {len(vektoren)} Vektoren, gefordert >=1000"

    abweichungen = 0
    rtl_cache = {}
    for handle, belegte_slots, generationen in vektoren:
        key = (frozenset(belegte_slots), tuple(sorted(generationen.items())))
        if key not in rtl_cache:
            modell = RTLObjectModell(max_slots=16)
            modell.lade(belegte_slots, generationen)
            rtl_cache[key] = modell
        rtl = rtl_cache[key]

        bit_formal = F_formal(handle, belegte_slots, generationen)
        bit_rtl = rtl.takt_schritt(handle)
        if bit_formal != bit_rtl:
            abweichungen += 1

    assert abweichungen == 0, f"{abweichungen} Abweichungen zwischen RTL und F_formal gefunden"
    print(f"    -> OK: {len(vektoren)} Vektoren geprueft, 0 Abweichungen RTL vs. F_formal")


def beweis_c_physische_hardware():
    print("[BEWEIS C] Physische Hardware-Ausfuehrung...")
    print("    -> OFFEN: keine physische Hardware vorhanden. Nicht als durchgefuehrt behauptet.")
    return "OFFEN"


def main():
    print("=== HARDWARE-BEWEISSCHICHT: Object (A/B/C, MyOS myobject.c::_verify_handle_locked) ===")
    beweis_a_repraesentationsinvarianz()
    beweis_b_rtl_gleich_formal()
    ergebnis_c = beweis_c_physische_hardware()
    print(f"\nErgebnis: A=BESTANDEN, B=BESTANDEN, C={ergebnis_c}")
    print("=== ALLE DURCHFUEHRBAREN PRUEFUNGEN BESTANDEN (C bewusst offen) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
