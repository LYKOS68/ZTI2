import sys
import threading

# --- ABCD-Kern (01_spezifikationen/ABCD.yaml) auf MyOS myqueue.c-Vertrag angewendet ---
# anker: ALPHA=Z(erfassen), BRAVO=T(umformen), CHARLIE=I(anweisen), DELTA=S(entscheiden)
# Permutation: [ALPHA, BRAVO, CHARLIE, DELTA]

class LaneQueue:
    """Der reale Zustandstraeger (wie queue_smoke.py) - hier vom ABCD-Loop umschlossen."""
    def __init__(self, maxsize=2):
        self._messages = []
        self._maxsize = maxsize
        self.dropped = 0

    def post(self, data, lane=0):
        if len(self._messages) >= self._maxsize:
            self.dropped += 1
            return False
        self._messages.append({"data": data, "lane": lane})
        return True

    def select(self, lane):
        """Kein Vollscan-Aequivalent noetig: direktes Filtern der (kleinen) Liste,
        analog myqueue_peek_select. Entfernt den Treffer (wie wait_select)."""
        for i, m in enumerate(self._messages):
            if m["lane"] == lane:
                return self._messages.pop(i)
        return None


# --- ALPHA: Z, erfassen ---
class Alpha:
    def process(self, raw_input, state):
        return {"kommando": raw_input["kommando"], "lane": raw_input.get("lane"), "data": raw_input.get("data")}


# --- BRAVO: T, umformen - reale Queue-Operation ---
class Bravo:
    def __init__(self, queue: LaneQueue):
        self.queue = queue

    def process(self, payload_1, state):
        if payload_1["kommando"] == "POST":
            ok = self.queue.post(payload_1["data"], payload_1["lane"])
            return {"kommando": "POST", "ok": ok, "lane": payload_1["lane"]}
        elif payload_1["kommando"] == "SELECT":
            treffer = self.queue.select(payload_1["lane"])
            return {"kommando": "SELECT", "ok": treffer is not None, "treffer": treffer, "lane": payload_1["lane"]}
        raise ValueError(f"Unbekanntes Kommando: {payload_1['kommando']}")


# --- CHARLIE: I, anweisen - reichert um Entscheidungs-Information an ---
class Charlie:
    def process(self, payload_2, state):
        if payload_2["kommando"] == "POST" and not payload_2["ok"]:
            return {**payload_2, "gueltig": False, "fehler": "Queue voll (DROP)"}
        if payload_2["kommando"] == "SELECT" and not payload_2["ok"]:
            return {**payload_2, "gueltig": False, "fehler": "Kein Treffer fuer Lane"}
        return {**payload_2, "gueltig": True}


# --- DELTA: S, entscheiden ---
class Delta:
    def synthesize(self, candidate_payload, state):
        return 1 if candidate_payload.get("gueltig") else 0

    def apply(self, candidate_payload, state):
        state["data"] = candidate_payload
        state["status"] = "UPDATED"

    def reset(self, state):
        state["status"] = "CLEAN"


class ABCDLoop:
    def __init__(self, maxsize=2):
        self.queue = LaneQueue(maxsize=maxsize)
        self.alpha = Alpha()
        self.bravo = Bravo(self.queue)
        self.charlie = Charlie()
        self.delta = Delta()
        self.state = {"data": None, "hash": None, "latency_ms": 0.0, "history": [],
                       "status": "SLEEP", "tick": 0}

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
        self.state["history"].append({"tick": self.state["tick"], "bit": bit, "kommando": raw_input["kommando"]})
        return bit, candidate_payload


def test_post_erfolgreich_bit1():
    print("[1] POST in freie Queue -> BIT=1, UPDATED...")
    loop = ABCDLoop(maxsize=2)
    bit, ergebnis = loop.step({"kommando": "POST", "lane": 1, "data": "A"})
    assert bit == 1, f"Erwartet BIT=1, war {bit}"
    assert loop.state["status"] == "UPDATED"
    print(f"    -> OK: BIT=1, STATUS=UPDATED, Ergebnis={ergebnis['ok']}")
    return loop


def test_post_bei_voller_queue_bit0_reset():
    print("[2] POST bei voller Queue (DROP) -> BIT=0, STATUS=CLEAN, keine Bindung...")
    loop = test_post_erfolgreich_bit1()
    loop.step({"kommando": "POST", "lane": 1, "data": "B"})  # Queue jetzt voll (maxsize=2)
    bit, ergebnis = loop.step({"kommando": "POST", "lane": 1, "data": "C"})
    assert bit == 0, f"Erwartet BIT=0 bei voller Queue, war {bit}"
    assert loop.state["status"] == "CLEAN", f"Status war {loop.state['status']}, erwartet CLEAN"
    assert ergebnis["fehler"] == "Queue voll (DROP)"
    print(f"    -> OK: DROP korrekt erkannt, BIT=0, STATUS=CLEAN, Fehler='{ergebnis['fehler']}'")


def test_select_treffer_bit1():
    print("[3] SELECT mit passender Lane -> BIT=1, liefert exakt die gepostete Nachricht...")
    loop = ABCDLoop(maxsize=4)
    loop.step({"kommando": "POST", "lane": 7, "data": "gesucht"})
    bit, ergebnis = loop.step({"kommando": "SELECT", "lane": 7})
    assert bit == 1, f"Erwartet BIT=1, war {bit}"
    assert loop.state["status"] == "UPDATED"
    assert ergebnis["treffer"]["data"] == "gesucht", f"Falscher Treffer: {ergebnis['treffer']}"
    print(f"    -> OK: BIT=1, Treffer='{ergebnis['treffer']['data']}'")


def test_select_ohne_treffer_bit0_reset():
    print("[4] SELECT auf leere/falsche Lane -> BIT=0, STATUS=CLEAN, keine Bindung...")
    loop = ABCDLoop(maxsize=4)
    loop.step({"kommando": "POST", "lane": 1, "data": "x"})
    bit, ergebnis = loop.step({"kommando": "SELECT", "lane": 99})
    assert bit == 0, f"Erwartet BIT=0, war {bit}"
    assert loop.state["status"] == "CLEAN"
    assert ergebnis["treffer"] is None
    print(f"    -> OK: kein Treffer -> BIT=0, STATUS=CLEAN, Fehler='{ergebnis['fehler']}'")


def main():
    print("=== ZTI ABCD-KERN SMOKE TEST: Queue (MyOS myqueue.c ueber ABCD.yaml-Ausfuehrungsschleife) ===")
    test_post_erfolgreich_bit1()
    test_post_bei_voller_queue_bit0_reset()
    test_select_treffer_bit1()
    test_select_ohne_treffer_bit0_reset()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
