import sys

# --- Hardware-Beweisschicht (Stufe 2) fuer Queue-SELECT (MyOS myqueue.c::peek_select-Vertrag) ---
# Gleiche Methodik, dritter Mechanismus derselben Klasse (adressierend, seiteneffektfrei,
# Klassifikation 0/1). NICHT abgedeckt: POST/Kapazitaets-Gate - andere Klasse (atomares
# Zustandsgate, kein Lookup), hier bewusst ausgeklammert.
#
# BEWEIS A: Repraesentationsinvarianz  canon(x)=canon(y) => J(x)=J(y)
# BEWEIS B: RTL(v) = F_formal(v) fuer >=1000 deterministische Testvektoren
# BEWEIS C: physische Hardware-Ausfuehrung — AUSDRUECKLICH OFFEN

def canon(kriterium):
    """Kanonisiert zwei Repraesentationen desselben Selektionskriteriums:
    (lane, filter_stage)-Tupel oder {'lane':..,'filter_stage':..}-Dict."""
    if isinstance(kriterium, tuple) and len(kriterium) == 2:
        lane, fs = kriterium
        if isinstance(lane, int) and isinstance(fs, int) and not isinstance(lane, bool) and not isinstance(fs, bool):
            return (lane, fs)
        return None
    if isinstance(kriterium, dict) and set(kriterium.keys()) == {"lane", "filter_stage"}:
        lane, fs = kriterium["lane"], kriterium["filter_stage"]
        if isinstance(lane, int) and isinstance(fs, int):
            return (lane, fs)
        return None
    return None


def F_formal(kriterium, messages):
    """Formale Referenzfunktion: Kriterium -> Bit (1 = mindestens eine Nachricht passt).
    messages: Liste von (lane, filter_stage)-Tupeln (bereits in der Queue). Reine
    Klassifikation, kein Entfernen/Zustellen - 1:1 zu myqueue_peek_select()."""
    kanon = canon(kriterium)
    if kanon is None:
        return 0
    lane, fs = kanon
    for m_lane, m_fs in messages:
        if m_lane == lane and m_fs == fs:
            return 1
    return 0


class RTLQueueSelectModell:
    """Register-/Takt-Modell: feste Anzahl Nachrichten-Slots, je ein Lane- und
    Filter-Stage-Register (Hardware-Analogie: begrenzte Queue-Tiefe, wie IPC_QUEUE_SIZE)."""
    def __init__(self, max_slots=8):
        self.max_slots = max_slots
        self.reg_LANE = [-1] * max_slots
        self.reg_FS = [-1] * max_slots
        self.reg_BELEGT = 0
        self.reg_PHI = 0

    def lade(self, messages):
        assert len(messages) <= self.max_slots, "Testaufbau: mehr Nachrichten als Register-Slots"
        for slot in range(self.max_slots):
            if slot < len(messages):
                self.reg_LANE[slot], self.reg_FS[slot] = messages[slot]
            else:
                self.reg_LANE[slot], self.reg_FS[slot] = -1, -1
        self.reg_BELEGT = len(messages)

    def takt_schritt(self, kriterium):
        """Exakt EIN deterministischer Takt: Kriterium -> Register-Scan -> Bit."""
        self.reg_PHI = (self.reg_PHI + 1) & 0x3F
        kanon = canon(kriterium)
        if kanon is None:
            return 0
        lane, fs = kanon
        for slot in range(self.reg_BELEGT):
            if self.reg_LANE[slot] == lane and self.reg_FS[slot] == fs:
                return 1
        return 0


def beweis_a_repraesentationsinvarianz():
    print("[BEWEIS A] Repraesentationsinvarianz: canon(x)=canon(y) => J(x)=J(y)")
    messages = [(1, 0), (3, 2), (5, 1)]

    x1 = (3, 2)
    x2 = {"lane": 3, "filter_stage": 2}
    assert canon(x1) == canon(x2) == (3, 2)
    j1, j2 = F_formal(x1, messages), F_formal(x2, messages)
    assert j1 == j2 == 1, f"j1={j1}, j2={j2}"
    print(f"    -> OK: canon((3,2))=canon({{'lane':3,'filter_stage':2}})=(3,2), Treffer: {j1}")

    y1 = (9, 9)
    y2 = {"lane": 9, "filter_stage": 9}
    assert canon(y1) == canon(y2) == (9, 9)
    jy1, jy2 = F_formal(y1, messages), F_formal(y2, messages)
    assert jy1 == jy2 == 0
    print(f"    -> OK: canon((9,9))=canon({{...}})=(9,9), kein Treffer, identisch: {jy1}")

    z = {"lane": "eins", "filter_stage": 0}
    assert canon(z) is None
    assert F_formal(z, messages) == 0
    print(f"    -> OK: fehlerhafte Repraesentation -> canon=None -> F_formal=0 (kein Crash)")


def erzeuge_deterministische_vektoren():
    konfigurationen = [
        [(1, 0), (3, 2), (5, 1)],
        [(0, 0), (0, 1), (2, 2), (7, 7)],
        [(4, 4), (4, 5), (6, 0), (1, 1), (9, 2)],
    ]
    vektoren = []
    for messages in konfigurationen:
        for lane in range(-2, 22):
            for fs in range(-1, 15):
                vektoren.append(((lane, fs), messages))
    return vektoren


def beweis_b_rtl_gleich_formal():
    print("[BEWEIS B] RTL(v) = F_formal(v) fuer alle deterministischen Testvektoren...")
    vektoren = erzeuge_deterministische_vektoren()
    assert len(vektoren) >= 1000, f"Nur {len(vektoren)} Vektoren, gefordert >=1000"

    abweichungen = 0
    rtl_cache = {}
    for kriterium, messages in vektoren:
        key = tuple(messages)
        if key not in rtl_cache:
            modell = RTLQueueSelectModell(max_slots=8)
            modell.lade(messages)
            rtl_cache[key] = modell
        rtl = rtl_cache[key]

        bit_formal = F_formal(kriterium, messages)
        bit_rtl = rtl.takt_schritt(kriterium)
        if bit_formal != bit_rtl:
            abweichungen += 1

    assert abweichungen == 0, f"{abweichungen} Abweichungen zwischen RTL und F_formal gefunden"
    print(f"    -> OK: {len(vektoren)} Vektoren geprueft, 0 Abweichungen RTL vs. F_formal")


def beweis_c_physische_hardware():
    print("[BEWEIS C] Physische Hardware-Ausfuehrung...")
    print("    -> OFFEN: keine physische Hardware vorhanden. Nicht als durchgefuehrt behauptet.")
    return "OFFEN"


def main():
    print("=== HARDWARE-BEWEISSCHICHT: Queue-SELECT (A/B/C, MyOS myqueue.c::peek_select) ===")
    beweis_a_repraesentationsinvarianz()
    beweis_b_rtl_gleich_formal()
    ergebnis_c = beweis_c_physische_hardware()
    print(f"\nErgebnis: A=BESTANDEN, B=BESTANDEN, C={ergebnis_c}")
    print("HINWEIS: Deckt nur SELECT/peek ab, NICHT POST/Kapazitaets-Gate (andere Beweisklasse).")
    print("=== ALLE DURCHFUEHRBAREN PRUEFUNGEN BESTANDEN (C bewusst offen) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
