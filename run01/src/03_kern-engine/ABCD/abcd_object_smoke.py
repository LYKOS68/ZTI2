import sys

# --- ABCD-Kern (01_spezifikationen/ABCD.yaml) auf MyOS myobject.c-Vertrag angewendet ---
# anker: ALPHA=Z(erfassen), BRAVO=T(umformen), CHARLIE=I(anweisen), DELTA=S(entscheiden)
# execution_loop: W1(input,state)->payload_1 -> W2(payload_1,state)->payload_2
#                 -> W3(payload_2,state)->candidate_payload -> DELTA.SYNTHESIZE(...)->BIT
#                 -> BIT==1: APPLY (STATE=UPDATED) sonst RESET (STATE=CLEAN)
# Permutation hier: [ALPHA, BRAVO, CHARLIE, DELTA] (gueltig laut ABCD.yaml execution_loop.valid_permutations)

class InvalidHandleError(Exception):
    pass


class ObjectSlots:
    """Der reale Zustandstraeger (wie object_manager.py) - hier vom ABCD-Loop umschlossen."""
    def __init__(self):
        self._slots = {}
        self._generations = {}
        self._next_slot = 1

    def register(self, data):
        slot = self._next_slot
        self._next_slot += 1
        self._generations[slot] = self._generations.get(slot, 0) + 1
        self._slots[slot] = {"data": data, "ref_count": 1}
        return f"OBJ-{slot}-{self._generations[slot]}"

    def decode(self, handle):
        parts = handle.split("-")
        if len(parts) != 3 or parts[0] != "OBJ":
            raise InvalidHandleError(f"Malformed handle: {handle}")
        return int(parts[1]), int(parts[2])

    def verify(self, slot, generation):
        if slot not in self._slots:
            raise InvalidHandleError(f"Handle refers to an empty or destroyed slot: {slot}")
        if self._generations.get(slot, 0) != generation:
            raise InvalidHandleError(f"Stale handle: {slot}")


# --- ALPHA: Z, erfassen - nimmt rohen Input entgegen, erfasst die Absicht ---
class Alpha:
    def process(self, raw_input, state):
        """Erfasst WAS verlangt wird: (kommando, handle_oder_daten)."""
        return {"kommando": raw_input["kommando"], "arg": raw_input["arg"]}


# --- BRAVO: T, umformen - fuehrt die tatsaechliche Zustandsaenderung am ObjectManager aus ---
class Bravo:
    def __init__(self, objekte: ObjectSlots):
        self.objekte = objekte

    def process(self, payload_1, state):
        """Umformen: fuehrt REGISTER oder DEREF aus, produziert das rohe Ergebnis."""
        if payload_1["kommando"] == "REGISTER":
            handle = self.objekte.register(payload_1["arg"])
            return {"kommando": "REGISTER", "handle": handle, "ok": True}
        elif payload_1["kommando"] == "ACCESS":
            handle = payload_1["arg"]
            try:
                slot, gen = self.objekte.decode(handle)
                return {"kommando": "ACCESS", "handle": handle, "slot": slot, "gen": gen, "ok": True}
            except InvalidHandleError as e:
                return {"kommando": "ACCESS", "handle": handle, "ok": False, "fehler": str(e)}
        raise ValueError(f"Unbekanntes Kommando: {payload_1['kommando']}")


# --- CHARLIE: I, anweisen - liefert die WIE-Information: adressiert/beschreibt das Ergebnis ---
class Charlie:
    def __init__(self, objekte: ObjectSlots):
        self.objekte = objekte

    def process(self, payload_2, state):
        """Anweisen: reichert um die fuer DELTA entscheidungsrelevante Information an."""
        if not payload_2.get("ok", False):
            return {**payload_2, "gueltig": False}
        if payload_2["kommando"] == "REGISTER":
            return {**payload_2, "gueltig": True}
        if payload_2["kommando"] == "ACCESS":
            try:
                self.objekte.verify(payload_2["slot"], payload_2["gen"])
                return {**payload_2, "gueltig": True}
            except InvalidHandleError as e:
                return {**payload_2, "gueltig": False, "fehler": str(e)}
        return {**payload_2, "gueltig": False}


# --- DELTA: S, entscheiden - Synthese + binaeres Gate, bindet oder setzt zurueck ---
class Delta:
    def synthesize(self, candidate_payload, state):
        """SYNTHESIZE(candidate_payload, state) -> bit (0/1)."""
        return 1 if candidate_payload.get("gueltig") else 0

    def apply(self, candidate_payload, state):
        state["data"] = candidate_payload
        state["status"] = "UPDATED"

    def reset(self, state):
        state["status"] = "CLEAN"


class ABCDLoop:
    """execution_loop aus ABCD.yaml, Permutation [ALPHA, BRAVO, CHARLIE, DELTA]."""
    def __init__(self):
        self.objekte = ObjectSlots()
        self.alpha = Alpha()
        self.bravo = Bravo(self.objekte)
        self.charlie = Charlie(self.objekte)
        self.delta = Delta()
        self.state = {"data": None, "hash": None, "latency_ms": 0.0, "history": [],
                       "status": "SLEEP", "tick": 0}

    def step(self, raw_input):
        self.state["tick"] += 1
        payload_1 = self.alpha.process(raw_input, self.state)          # step_1: W1
        payload_2 = self.bravo.process(payload_1, self.state)          # step_2: W2
        candidate_payload = self.charlie.process(payload_2, self.state)  # step_3: W3
        bit = self.delta.synthesize(candidate_payload, self.state)     # step_4: DELTA.SYNTHESIZE
        if bit == 1:                                                   # step_5: Gate
            self.delta.apply(candidate_payload, self.state)
        else:
            self.delta.reset(self.state)
        self.state["history"].append({"tick": self.state["tick"], "bit": bit, "kommando": raw_input["kommando"]})
        return bit, candidate_payload


def test_register_ist_bit1_und_updated():
    print("[1] ALPHA->BRAVO->CHARLIE->DELTA: REGISTER muss BIT=1 und STATUS=UPDATED ergeben...")
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"kommando": "REGISTER", "arg": "nutzdaten-A"})
    assert bit == 1, f"REGISTER haette BIT=1 liefern muessen, war {bit}"
    assert loop.state["status"] == "UPDATED", f"Status war {loop.state['status']}, erwartet UPDATED"
    assert ergebnis["handle"] == "OBJ-1-1", f"Unerwartetes Handle: {ergebnis['handle']}"
    print(f"    -> OK: BIT=1, STATUS=UPDATED, Handle={ergebnis['handle']}")
    return loop, ergebnis["handle"]


def test_access_gueltiges_handle_bit1():
    print("[2] ACCESS auf gueltiges Handle -> BIT=1, UPDATED...")
    loop, handle = test_register_ist_bit1_und_updated()
    bit, ergebnis = loop.step({"kommando": "ACCESS", "arg": handle})
    assert bit == 1, f"Gueltiger ACCESS haette BIT=1 liefern muessen, war {bit}"
    assert loop.state["status"] == "UPDATED"
    print(f"    -> OK: gueltiges Handle {handle} -> BIT=1")
    return loop


def test_access_ungueltiges_handle_bit0_reset():
    print("[3] ACCESS auf erfundenes/zerstoertes Handle -> BIT=0, STATUS=CLEAN (RESET, keine Bindung)...")
    loop = ABCDLoop()
    loop.step({"kommando": "REGISTER", "arg": "x"})
    bit, ergebnis = loop.step({"kommando": "ACCESS", "arg": "OBJ-999-1"})
    assert bit == 0, f"Ungueltiges Handle haette BIT=0 liefern muessen, war {bit}"
    assert loop.state["status"] == "CLEAN", f"Status war {loop.state['status']}, erwartet CLEAN"
    assert ergebnis["gueltig"] is False
    print(f"    -> OK: unbekanntes Handle -> BIT=0, STATUS=CLEAN, Fehler='{ergebnis['fehler']}'")


def test_history_waechst_monoton_pro_tick():
    print("[4] shared_state.history und tick wachsen bei jedem step() deterministisch...")
    loop = ABCDLoop()
    for i in range(3):
        loop.step({"kommando": "REGISTER", "arg": f"d{i}"})
    assert loop.state["tick"] == 3, f"tick war {loop.state['tick']}, erwartet 3"
    assert len(loop.state["history"]) == 3, f"history-Laenge war {len(loop.state['history'])}, erwartet 3"
    assert all(h["bit"] == 1 for h in loop.state["history"])
    print(f"    -> OK: tick={loop.state['tick']}, history-Eintraege={len(loop.state['history'])}, alle BIT=1")


def main():
    print("=== ZTI ABCD-KERN SMOKE TEST: Object (MyOS myobject.c ueber ABCD.yaml-Ausfuehrungsschleife) ===")
    test_register_ist_bit1_und_updated()
    test_access_gueltiges_handle_bit1()
    test_access_ungueltiges_handle_bit0_reset()
    test_history_waechst_monoton_pro_tick()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
