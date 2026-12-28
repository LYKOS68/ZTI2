import sys

# --- ABCD-Kern (ABCD.yaml) auf MyOS WaitBlock-Vertrag angewendet ---
# Vertrag: 04_chrono-loop/minimal_waitblock.py::wait_for(target_status) - im Unterschied
# zu waitblock_smoke.py (I=OFFEN, hartcodiertes "WAKE") ist target_status hier ein echter
# Parameter -> I real belegt.
# anker: ALPHA=Z(erfassen), BRAVO=T(umformen), CHARLIE=I(anweisen), DELTA=S(entscheiden)

class WaitState:
    def __init__(self):
        self.status = "SLEEP"


# --- ALPHA: Z, erfassen ---
class Alpha:
    def process(self, raw_input, state):
        return {"kommando": raw_input["kommando"], "target_status": raw_input.get("target_status"),
                "new_status": raw_input.get("new_status")}


# --- BRAVO: T, umformen - reale Zustandsaenderung (SET) oder reines Signal (SIGNAL_ONLY) ---
class Bravo:
    def __init__(self, ws: WaitState):
        self.ws = ws

    def process(self, payload_1, state):
        if payload_1["kommando"] == "SET":
            self.ws.status = payload_1["new_status"]
            return {**payload_1, "transition_erfolgt": True}
        elif payload_1["kommando"] == "SIGNAL_ONLY":
            return {**payload_1, "transition_erfolgt": False}
        raise ValueError(f"Unbekanntes Kommando: {payload_1['kommando']}")


# --- CHARLIE: I, anweisen - target_status adressiert, worauf sich die Wartebedingung bezieht ---
class Charlie:
    def __init__(self, ws: WaitState):
        self.ws = ws

    def process(self, payload_2, state):
        ziel_erreicht = (self.ws.status == payload_2["target_status"])
        return {**payload_2, "ziel_erreicht": ziel_erreicht, "aktueller_status": self.ws.status}


# --- DELTA: S, entscheiden - Gate: nur ECHTE Transition zu diesem Ziel bindet ---
class Delta:
    def synthesize(self, candidate_payload, state):
        # Bindet nur, wenn Ziel erreicht UND es eine echte Transition war (kein spurious wakeup)
        return 1 if (candidate_payload["ziel_erreicht"] and candidate_payload["transition_erfolgt"]) else 0

    def apply(self, candidate_payload, state):
        state["data"] = candidate_payload
        state["status"] = "UPDATED"

    def reset(self, state):
        state["status"] = "CLEAN"


class ABCDLoop:
    def __init__(self):
        self.ws = WaitState()
        self.alpha = Alpha()
        self.bravo = Bravo(self.ws)
        self.charlie = Charlie(self.ws)
        self.delta = Delta()
        self.state = {"data": None, "status": "SLEEP", "tick": 0, "history": []}

    def step(self, raw_input):
        self.state["tick"] += 1
        payload_1 = self.alpha.process(raw_input, self.state)
        payload_2 = self.bravo.process(payload_1, self.state)
        candidate_payload = self.charlie.process(payload_2, self.state)
        bit = self.delta.synthesize(candidate_payload, self.state)
        if bit == 1:
            self.delta.apply(candidate_payload, self.state)
        else:
            self.delta.reset(self.state)
        self.state["history"].append({"tick": self.state["tick"], "bit": bit})
        return bit, candidate_payload


def test_set_erreicht_ziel_bit1():
    print("[1] SET auf target_status -> echte Transition, Ziel erreicht, BIT=1...")
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"kommando": "SET", "target_status": "WAKE", "new_status": "WAKE"})
    assert bit == 1, f"Erwartet BIT=1, war {bit}"
    assert loop.state["status"] == "UPDATED"
    print(f"    -> OK: BIT=1, STATUS=UPDATED, aktueller Status={ergebnis['aktueller_status']}")


def test_set_falsches_ziel_bit0():
    print("[2] SET auf ANDEREN Status als target_status -> Ziel nicht erreicht, BIT=0...")
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"kommando": "SET", "target_status": "WAKE", "new_status": "RUNNING"})
    assert bit == 0, f"Erwartet BIT=0, war {bit}"
    assert loop.state["status"] == "CLEAN"
    print(f"    -> OK: BIT=0, STATUS=CLEAN (Status ist '{ergebnis['aktueller_status']}', nicht 'WAKE')")


def test_signal_only_spurious_wakeup_bit0():
    print("[3] SIGNAL_ONLY (False Wakeup, keine echte Transition) trotz zufaellig passendem Status -> BIT=0...")
    loop = ABCDLoop()
    loop.ws.status = "WAKE"  # Status ist bereits zufaellig korrekt, aber KEINE Transition in diesem Schritt
    bit, ergebnis = loop.step({"kommando": "SIGNAL_ONLY", "target_status": "WAKE"})
    assert bit == 0, f"Erwartet BIT=0 (spurious wakeup darf nicht binden), war {bit}"
    assert loop.state["status"] == "CLEAN"
    assert ergebnis["ziel_erreicht"] is True and ergebnis["transition_erfolgt"] is False
    print(f"    -> OK: Ziel zufaellig erreicht, aber keine echte Transition -> BIT=0, STATUS=CLEAN")


def test_verschiedene_targets_unterscheidbar():
    print("[4] target_status ist echte Information: verschiedene Ziele -> verschiedene Ergebnisse...")
    loop_a = ABCDLoop()
    bit_a, _ = loop_a.step({"kommando": "SET", "target_status": "RUNNING", "new_status": "RUNNING"})
    loop_b = ABCDLoop()
    bit_b, _ = loop_b.step({"kommando": "SET", "target_status": "CLEAN", "new_status": "RUNNING"})
    assert bit_a == 1 and bit_b == 0, f"bit_a={bit_a}, bit_b={bit_b}"
    print(f"    -> OK: gleiche Transition (->RUNNING), verschiedene target_status -> bit_a=1, bit_b=0")


def main():
    print("=== ZTI ABCD-KERN SMOKE TEST: WaitBlock (minimal_waitblock.py-Vertrag, echtes I=target_status) ===")
    test_set_erreicht_ziel_bit1()
    test_set_falsches_ziel_bit0()
    test_signal_only_spurious_wakeup_bit0()
    test_verschiedene_targets_unterscheidbar()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
