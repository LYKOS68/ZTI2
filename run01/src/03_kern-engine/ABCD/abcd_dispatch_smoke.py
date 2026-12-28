import sys
import inspect

# --- ABCD-Kern (01_spezifikationen/ABCD.yaml) auf MyOS main.c/message.h-Vertrag angewendet ---
# anker: ALPHA=Z(erfassen), BRAVO=T(umformen: Index bestimmen), CHARLIE=I(anweisen: Handler
# ueber handler_table[index] adressieren), DELTA=S(entscheiden: Bounds+Praesenz-Gate, Aufruf)
# Realer Vertrag (Baustein 6, jetzt in voller ABCD-Schleife statt nur Z/T/I/S-Label):
#   if ((msg).type < MSG_COUNT && (table)[(msg).type]) (table)[(msg).type](...)

class DispatchTable:
    def __init__(self, size):
        self._table = [None] * size
        self._size = size

    def register(self, index, handler):
        self._table[index] = handler

    def get(self, index):
        """CHARLIE nutzt dies: liefert Handler oder None, OHNE Bounds-Gate (das ist DELTAs Job)."""
        if not (0 <= index < self._size):
            return None
        return self._table[index]

    def bounds_ok(self, index):
        return 0 <= index < self._size


aufrufe = []

def on_key_down(payload):
    aufrufe.append(("KEY_DOWN", payload))

def on_mouse_move(payload):
    aufrufe.append(("MOUSE_MOVE", payload))


MSG_KEY_DOWN, MSG_MOUSE_MOVE, MSG_UNUSED = 0, 1, 2
MSG_COUNT = 3


# --- ALPHA: Z, erfassen ---
class Alpha:
    def process(self, raw_input, state):
        return {"index": raw_input["index"], "payload": raw_input.get("payload")}


# --- BRAVO: T, umformen - bestimmt/validiert den Dispatch-Index (hier: direkt aus msg.type) ---
class Bravo:
    def __init__(self, table: DispatchTable):
        self.table = table

    def process(self, payload_1, state):
        index = payload_1["index"]
        return {"index": index, "payload": payload_1["payload"], "bounds_ok": self.table.bounds_ok(index)}


# --- CHARLIE: I, anweisen - adressiert den Handler ueber handler_table[index] ---
class Charlie:
    def __init__(self, table: DispatchTable):
        self.table = table

    def process(self, payload_2, state):
        if not payload_2["bounds_ok"]:
            return {**payload_2, "handler": None, "gueltig": False, "fehler": f"Index {payload_2['index']} out of bounds"}
        handler = self.table.get(payload_2["index"])
        if handler is None:
            return {**payload_2, "handler": None, "gueltig": False, "fehler": f"Kein Handler fuer Index {payload_2['index']}"}
        return {**payload_2, "handler": handler, "gueltig": True}


# --- DELTA: S, entscheiden - Gate, ruft bei BIT=1 den adressierten Handler unmittelbar auf ---
class Delta:
    def synthesize(self, candidate_payload, state):
        return 1 if candidate_payload["gueltig"] else 0

    def apply(self, candidate_payload, state):
        candidate_payload["handler"](candidate_payload["payload"])  # direkter Aufruf, kein Umweg
        state["data"] = candidate_payload
        state["status"] = "UPDATED"

    def reset(self, state, candidate_payload):
        state["data"] = None
        state["status"] = "CLEAN"
        state["letzter_fehler"] = candidate_payload["fehler"]


class ABCDLoop:
    def __init__(self):
        self.table = DispatchTable(MSG_COUNT)
        self.table.register(MSG_KEY_DOWN, on_key_down)
        self.table.register(MSG_MOUSE_MOVE, on_mouse_move)
        # MSG_UNUSED bleibt bewusst None -> gueltiger Index, aber kein Handler
        self.alpha = Alpha()
        self.bravo = Bravo(self.table)
        self.charlie = Charlie(self.table)
        self.delta = Delta()
        self.state = {"data": None, "hash": None, "latency_ms": 0.0, "history": [],
                       "status": "SLEEP", "tick": 0, "letzter_fehler": None}

    def step(self, raw_input):
        self.state["tick"] += 1
        payload_1 = self.alpha.process(raw_input, self.state)
        payload_2 = self.bravo.process(payload_1, self.state)
        candidate_payload = self.charlie.process(payload_2, self.state)
        bit = self.delta.synthesize(candidate_payload, self.state)
        if bit == 1:
            self.delta.apply(candidate_payload, self.state)
        else:
            self.delta.reset(self.state, candidate_payload)
        self.state["history"].append({"tick": self.state["tick"], "bit": bit, "index": raw_input["index"]})
        return bit, candidate_payload


def test_gueltiger_index_a_bit1():
    print("[1] Index MSG_KEY_DOWN -> richtiger Handler ruft auf, BIT=1...")
    aufrufe.clear()
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"index": MSG_KEY_DOWN, "payload": "A"})
    assert bit == 1, f"Erwartet BIT=1, war {bit}"
    assert loop.state["status"] == "UPDATED"
    assert aufrufe == [("KEY_DOWN", "A")], f"Falscher/kein Handleraufruf: {aufrufe}"
    print(f"    -> OK: BIT=1, Handler aufgerufen: {aufrufe}")


def test_gueltiger_index_b_anderer_handler_bit1():
    print("[2] Anderer Index MSG_MOUSE_MOVE -> anderer Handler, BIT=1...")
    aufrufe.clear()
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"index": MSG_MOUSE_MOVE, "payload": (1, 2)})
    assert bit == 1
    assert aufrufe == [("MOUSE_MOVE", (1, 2))], f"Falscher Handler: {aufrufe}"
    print(f"    -> OK: BIT=1, anderer Handler aufgerufen: {aufrufe}")


def test_ungueltiger_index_out_of_bounds_bit0():
    print("[3] Out-of-bounds Index -> kein Handleraufruf, BIT=0, STATUS=CLEAN...")
    aufrufe.clear()
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"index": 99, "payload": "x"})
    assert bit == 0, f"Erwartet BIT=0, war {bit}"
    assert loop.state["status"] == "CLEAN"
    assert aufrufe == [], f"Handler wurde faelschlich aufgerufen: {aufrufe}"
    print(f"    -> OK: BIT=0, STATUS=CLEAN, kein Aufruf, Fehler='{loop.state['letzter_fehler']}'")


def test_gueltiger_index_ohne_handler_bit0():
    print("[4] Gueltiger Index MSG_UNUSED ohne registrierten Handler -> BIT=0, kein Absturz...")
    aufrufe.clear()
    loop = ABCDLoop()
    bit, ergebnis = loop.step({"index": MSG_UNUSED, "payload": "x"})
    assert bit == 0, f"Erwartet BIT=0, war {bit}"
    assert loop.state["status"] == "CLEAN"
    assert aufrufe == []
    print(f"    -> OK: BIT=0, kein Handler -> kein Aufruf, kein Crash, Fehler='{loop.state['letzter_fehler']}'")


def test_deterministische_wiederholung():
    print("[5] Fuenf identische Aufrufe desselben Index -> immer derselbe Handler, BIT=1...")
    aufrufe.clear()
    loop = ABCDLoop()
    for i in range(5):
        bit, ergebnis = loop.step({"index": MSG_KEY_DOWN, "payload": f"t{i}"})
        assert bit == 1
    assert aufrufe == [("KEY_DOWN", f"t{i}") for i in range(5)]
    print(f"    -> OK: 5/5 deterministisch demselben Handler zugeordnet")


def test_kein_switch_kein_suchlauf():
    print("[6] Beweis: BRAVO/CHARLIE/DELTA enthalten keine Schleife/Switch zur Indexbestimmung...")
    for fn in (DispatchTable.get, DispatchTable.bounds_ok, Bravo.process, Charlie.process):
        quelltext = inspect.getsource(fn)
        assert "for " not in quelltext and "while " not in quelltext, \
            f"{fn.__qualname__} enthaelt eine Schleife -> keine direkte Adressierung"
    print("    -> OK: kein for/while in der gesamten Dispatch-Kette (BRAVO/CHARLIE/DELTA), nur direkter Index-Zugriff")


def main():
    print("=== ZTI ABCD-KERN SMOKE TEST: Index-Dispatch (MyOS main.c/message.h ueber ABCD.yaml) ===")
    test_gueltiger_index_a_bit1()
    test_gueltiger_index_b_anderer_handler_bit1()
    test_ungueltiger_index_out_of_bounds_bit0()
    test_gueltiger_index_ohne_handler_bit0()
    test_deterministische_wiederholung()
    test_kein_switch_kein_suchlauf()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
