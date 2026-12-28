import sys

# --- Hardware-Beweisschicht (Stufe 2, Methodik aus gatter_nachweis.py / check_j_ztis_hardware.py) ---
# angewendet auf den bereits ABCD/ZTI-II-bewiesenen Index-Dispatch-Mechanismus (MyOS main.c/message.h).
#
# BEWEIS A: Repraesentationsinvarianz  canon(x)=canon(y) => J(x)=J(y)
# BEWEIS B: RTL(v) = F_formal(v) fuer >=1000 deterministische Testvektoren
# BEWEIS C: physische Hardware-Ausfuehrung — AUSDRUECKLICH OFFEN, keine Hardware vorhanden
#
# F_formal() fuehrt KEINEN Handler aus — reine Klassifikationsfunktion, seiteneffektfrei.

def canon(x):
    """Kanonisiert zwei unterschiedliche Repraesentationen desselben Index auf einen int.
    Akzeptiert: rohen int-Index, oder One-Hot-Tupel (genau eine 1) -> Position der 1."""
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, tuple):
        einsen = [i for i, b in enumerate(x) if b]
        if len(einsen) != 1:
            return None
        return einsen[0]
    return None


def F_formal(x, size, table_presence):
    """Formale Referenzfunktion: Index -> Bit (1 = gueltiger Index MIT Handler, sonst 0).
    KEIN Handleraufruf, KEIN Seiteneffekt — reine Klassifikation, 1:1 zum MyOS-Vertrag
    'if ((msg).type < MSG_COUNT && (table)[(msg).type])'."""
    idx = canon(x)
    if idx is None:
        return 0
    if not (0 <= idx < size):
        return 0
    return 1 if idx in table_presence else 0


class RTLDispatchModell:
    """Register-/Takt-Modell (Stil gatter_nachweis.py: Z|T|I|Phi-Bloecke).
    Z = Index-Register, T = Handler-Praesenz-Bitmaske, I = Bounds+Bit-Gate, Phi = Taktzaehler."""
    def __init__(self, size):
        self.size = size
        self.reg_Z = 0
        self.reg_T = 0
        self.reg_PHI = 0

    def lade_tabelle(self, table_presence):
        mask = 0
        for i in table_presence:
            if 0 <= i < 16:
                mask |= (1 << i)
        self.reg_T = mask & 0xFFFF

    def takt_schritt(self, index):
        """Exakt EIN deterministischer Takt: Z0 -> I-Gate -> Bit, Phi inkrementiert."""
        idx = canon(index)
        if idx is None:
            self.reg_Z = 0
            self.reg_PHI = (self.reg_PHI + 1) & 0x3F
            return 0
        self.reg_Z = idx & 0xFFFF
        bounds_ok = 1 if (0 <= idx < self.size) else 0
        bit_gesetzt = ((self.reg_T >> idx) & 1) if (bounds_ok and idx < 16) else 0
        bit = 1 if (bounds_ok and bit_gesetzt) else 0
        self.reg_PHI = (self.reg_PHI + 1) & 0x3F
        return bit


def beweis_a_repraesentationsinvarianz():
    print("[BEWEIS A] Repraesentationsinvarianz: canon(x)=canon(y) => J(x)=J(y)")
    size, table = 8, {0, 2, 5, 7}

    # x1: roher int-Index. x2: aequivalentes One-Hot-Tupel derselben Position.
    x1 = 5
    x2 = (0, 0, 0, 0, 0, 1, 0, 0)  # Position 5 gesetzt
    assert canon(x1) == canon(x2) == 5, f"canon({x1})={canon(x1)}, canon({x2})={canon(x2)}"
    j1, j2 = F_formal(x1, size, table), F_formal(x2, size, table)
    assert j1 == j2, f"J(x1)={j1} != J(x2)={j2} trotz canon(x1)=canon(x2)"
    print(f"    -> OK: canon(5)=canon(one-hot@5)=5, F_formal identisch: {j1}")

    # Zweiter Fall: ungueltiger Index, ebenfalls in zwei Repraesentationen
    y1 = 3  # nicht in table
    y2 = (0, 0, 0, 1, 0, 0, 0, 0)
    assert canon(y1) == canon(y2) == 3
    jy1, jy2 = F_formal(y1, size, table), F_formal(y2, size, table)
    assert jy1 == jy2 == 0, f"jy1={jy1}, jy2={jy2}, erwartet beide 0"
    print(f"    -> OK: canon(3)=canon(one-hot@3)=3, F_formal identisch (kein Handler): {jy1}")

    # Kaputte Repraesentation (mehrere Einsen) -> canon liefert None -> None != None-Vergleich unnoetig,
    # aber F_formal muss dennoch definiert (0) bleiben
    z = (0, 1, 0, 1, 0, 0, 0, 0)  # zwei Einsen, ungueltige Kodierung
    assert canon(z) is None
    assert F_formal(z, size, table) == 0
    print(f"    -> OK: ungueltige One-Hot-Kodierung -> canon=None -> F_formal=0 (kein Crash)")


def erzeuge_deterministische_vektoren():
    """Deterministisch, kein Zufall: 3 feste Konfigurationen x ~350 Indizes = >=1000 Vektoren."""
    konfigurationen = [
        (4, {0, 2}),
        (8, {0, 2, 5, 7}),
        (16, {1, 3, 4, 6, 9, 11, 15}),
    ]
    vektoren = []
    for size, table in konfigurationen:
        for idx in range(-10, 340):
            vektoren.append((idx, size, table))
    return vektoren


def beweis_b_rtl_gleich_formal():
    print("[BEWEIS B] RTL(v) = F_formal(v) fuer alle deterministischen Testvektoren...")
    vektoren = erzeuge_deterministische_vektoren()
    assert len(vektoren) >= 1000, f"Nur {len(vektoren)} Vektoren, gefordert >=1000"

    abweichungen = 0
    rtl_cache = {}
    for idx, size, table in vektoren:
        key = (size, frozenset(table))
        if key not in rtl_cache:
            modell = RTLDispatchModell(size)
            modell.lade_tabelle(table)
            rtl_cache[key] = modell
        rtl = rtl_cache[key]

        bit_formal = F_formal(idx, size, table)
        bit_rtl = rtl.takt_schritt(idx)
        if bit_formal != bit_rtl:
            abweichungen += 1

    assert abweichungen == 0, f"{abweichungen} Abweichungen zwischen RTL und F_formal gefunden"
    print(f"    -> OK: {len(vektoren)} Vektoren geprueft, 0 Abweichungen RTL vs. F_formal")


def beweis_c_physische_hardware():
    print("[BEWEIS C] Physische Hardware-Ausfuehrung...")
    print("    -> OFFEN: keine physische Hardware vorhanden. Nicht als durchgefuehrt behauptet.")
    return "OFFEN"


def main():
    print("=== HARDWARE-BEWEISSCHICHT: Index-Dispatch (A/B/C, Methodik gatter_nachweis.py + check_j_ztis_hardware.py) ===")
    beweis_a_repraesentationsinvarianz()
    beweis_b_rtl_gleich_formal()
    ergebnis_c = beweis_c_physische_hardware()
    print(f"\nErgebnis: A=BESTANDEN, B=BESTANDEN, C={ergebnis_c}")
    print("=== ALLE DURCHFUEHRBAREN PRUEFUNGEN BESTANDEN (C bewusst offen) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
