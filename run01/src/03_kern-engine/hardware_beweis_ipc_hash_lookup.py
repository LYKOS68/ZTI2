import sys

# --- Hardware-Beweisschicht (Stufe 2) fuer IPC-Hash-Lookup (MyOS ipc.c::find_proc_unlocked) ---
# Gleiche Methodik wie hardware_beweis_dispatch.py, auf den bereits ABCD/ZTI-II-bewiesenen
# Hash-Lookup-Mechanismus angewendet. Bestehende IPCHashLookup-Implementierung (legacy/,
# ZTI-II/) wird NICHT veraendert - dies ist eine zusaetzliche, unabhaengige Beweisschicht.
#
# BEWEIS A: Repraesentationsinvarianz  canon(x)=canon(y) => J(x)=J(y)
# BEWEIS B: RTL(v) = F_formal(v) fuer >=1000 deterministische Testvektoren
# BEWEIS C: physische Hardware-Ausfuehrung — AUSDRUECKLICH OFFEN

def canon(x):
    """Kanonisiert zwei Repraesentationen derselben Ziel-ID: roher int oder {'id': int}."""
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, dict) and set(x.keys()) == {"id"} and isinstance(x["id"], int):
        return x["id"]
    return None


def F_formal(x, bucket_count, entries):
    """Formale Referenzfunktion: Ziel-ID -> Bit (1 = gefunden UND valid, sonst 0).
    entries: dict bucket_index -> Liste von (id, valid)-Tupeln. Reine Klassifikation,
    kein Objekt wird zurueckgegeben/gebunden - 1:1 zum MyOS-Vertrag find_proc_unlocked
    + proc->valid-Pruefung."""
    idx = canon(x)
    if idx is None:
        return 0
    bucket = idx % bucket_count
    for tid, valid in entries.get(bucket, []):
        if tid == idx:
            return 1 if valid else 0
    return 0


class RTLHashLookupModell:
    """Register-/Takt-Modell: pro Bucket eine feste Anzahl Id-/Valid-Register-Slots
    (Hardware-Analogie: begrenzte Kettenlaenge, wie IPC_MAX_PROCS/feste Tabellen in MyOS)."""
    def __init__(self, bucket_count, max_chain=4):
        self.bucket_count = bucket_count
        self.max_chain = max_chain
        self.reg_ID = [[-1] * max_chain for _ in range(bucket_count)]
        self.reg_VALID = [[0] * max_chain for _ in range(bucket_count)]
        self.reg_BELEGT = [0] * bucket_count
        self.reg_PHI = 0

    def lade(self, entries):
        for b in range(self.bucket_count):
            kette = entries.get(b, [])
            assert len(kette) <= self.max_chain, "Testaufbau: Kette ueberschreitet Register-Slots"
            for slot in range(self.max_chain):
                if slot < len(kette):
                    self.reg_ID[b][slot] = kette[slot][0]
                    self.reg_VALID[b][slot] = 1 if kette[slot][1] else 0
                else:
                    self.reg_ID[b][slot] = -1
                    self.reg_VALID[b][slot] = 0
            self.reg_BELEGT[b] = len(kette)

    def takt_schritt(self, target_id):
        """Exakt EIN deterministischer Takt: Ziel-ID -> Bucket -> Register-Kette -> Bit."""
        idx = canon(target_id)
        self.reg_PHI = (self.reg_PHI + 1) & 0x3F
        if idx is None:
            return 0
        b = idx % self.bucket_count
        bit = 0
        for slot in range(self.reg_BELEGT[b]):
            if self.reg_ID[b][slot] == idx:
                bit = self.reg_VALID[b][slot]
                break
        return bit


def beweis_a_repraesentationsinvarianz():
    print("[BEWEIS A] Repraesentationsinvarianz: canon(x)=canon(y) => J(x)=J(y)")
    bucket_count = 4
    entries = {0: [(4, True), (8, False)], 1: [(5, True)], 2: [], 3: [(3, True)]}

    x1 = 4
    x2 = {"id": 4}
    assert canon(x1) == canon(x2) == 4
    j1, j2 = F_formal(x1, bucket_count, entries), F_formal(x2, bucket_count, entries)
    assert j1 == j2 == 1, f"j1={j1}, j2={j2}"
    print(f"    -> OK: canon(4)=canon({{'id':4}})=4, F_formal identisch (valid): {j1}")

    y1, y2 = 8, {"id": 8}
    assert canon(y1) == canon(y2) == 8
    jy1, jy2 = F_formal(y1, bucket_count, entries), F_formal(y2, bucket_count, entries)
    assert jy1 == jy2 == 0, f"jy1={jy1}, jy2={jy2} (id 8 ist invalid)"
    print(f"    -> OK: canon(8)=canon({{'id':8}})=8, F_formal identisch (invalid -> 0): {jy1}")

    z = {"id": "nicht-int"}
    assert canon(z) is None
    assert F_formal(z, bucket_count, entries) == 0
    print(f"    -> OK: fehlerhafte Repraesentation -> canon=None -> F_formal=0 (kein Crash)")


def erzeuge_deterministische_vektoren():
    konfigurationen = [
        (4, {0: [(4, True), (8, False)], 1: [(5, True)], 2: [], 3: [(3, True)]}),
        (8, {0: [(0, True)], 2: [(2, True), (10, False)], 5: [(5, True), (13, True)], 7: []}),
        (16, {1: [(1, True)], 3: [(3, False)], 9: [(9, True), (25, True), (41, False)], 15: []}),
    ]
    vektoren = []
    for bucket_count, entries in konfigurationen:
        for idx in range(-10, 340):
            vektoren.append((idx, bucket_count, entries))
    return vektoren


def beweis_b_rtl_gleich_formal():
    print("[BEWEIS B] RTL(v) = F_formal(v) fuer alle deterministischen Testvektoren...")
    vektoren = erzeuge_deterministische_vektoren()
    assert len(vektoren) >= 1000, f"Nur {len(vektoren)} Vektoren, gefordert >=1000"

    abweichungen = 0
    rtl_cache = {}
    for idx, bucket_count, entries in vektoren:
        key = bucket_count
        if key not in rtl_cache:
            modell = RTLHashLookupModell(bucket_count)
            modell.lade(entries)
            rtl_cache[key] = modell
        rtl = rtl_cache[key]

        bit_formal = F_formal(idx, bucket_count, entries)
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
    print("=== HARDWARE-BEWEISSCHICHT: IPC-Hash-Lookup (A/B/C, MyOS ipc.c::find_proc_unlocked) ===")
    beweis_a_repraesentationsinvarianz()
    beweis_b_rtl_gleich_formal()
    ergebnis_c = beweis_c_physische_hardware()
    print(f"\nErgebnis: A=BESTANDEN, B=BESTANDEN, C={ergebnis_c}")
    print("=== ALLE DURCHFUEHRBAREN PRUEFUNGEN BESTANDEN (C bewusst offen) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
