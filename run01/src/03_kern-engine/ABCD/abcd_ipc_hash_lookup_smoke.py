import sys

# --- ABCD-Kern (01_spezifikationen/ABCD.yaml) auf MyOS ipc.c::find_proc_unlocked-Vertrag ---
# anker: ALPHA=Z(erfassen), BRAVO=T(umformen), CHARLIE=I(anweisen), DELTA=S(entscheiden)
# Realer Mechanismus (bereits in Baustein 7 verifiziert): Ziel-ID -> Hash-Bucket -> Kette
# -> Objekt oder NULL. Bewusst OHNE Ringpuffer und OHNE ipc_dispatch()-Vollscan (Baustein 7
# haelt diese Trennung fest - hier gilt sie unveraendert weiter).

class IPCHashLookup:
    def __init__(self, bucket_count=8):
        self._buckets = [[] for _ in range(bucket_count)]
        self._bucket_count = bucket_count

    def _hash_bucket(self, target_id):
        return target_id % self._bucket_count

    def register(self, target_id, obj):
        self._buckets[self._hash_bucket(target_id)].append((target_id, obj))

    def lookup(self, target_id):
        for tid, obj in self._buckets[self._hash_bucket(target_id)]:
            if tid == target_id:
                return obj
        return None


# --- ALPHA: Z, erfassen ---
class Alpha:
    def process(self, raw_input, state):
        return {"target_id": raw_input["target_id"]}


# --- BRAVO: T, umformen - fuehrt den realen Hash-Lookup aus ---
class Bravo:
    def __init__(self, table: IPCHashLookup):
        self.table = table

    def process(self, payload_1, state):
        objekt = self.table.lookup(payload_1["target_id"])
        return {"target_id": payload_1["target_id"], "objekt": objekt, "gefunden": objekt is not None}


# --- CHARLIE: I, anweisen - reichert um die entscheidungsrelevante Information an ---
class Charlie:
    def process(self, payload_2, state):
        if not payload_2["gefunden"]:
            return {**payload_2, "gueltig": False, "fehler": f"Ziel {payload_2['target_id']} nicht gefunden"}
        return {**payload_2, "gueltig": True}


# --- DELTA: S, entscheiden ---
class Delta:
    def synthesize(self, candidate_payload, state):
        return 1 if candidate_payload["gueltig"] else 0

    def apply(self, candidate_payload, state):
        state["data"] = candidate_payload
        state["status"] = "UPDATED"

    def reset(self, state, candidate_payload):
        state["data"] = None
        state["status"] = "CLEAN"
        state["letzter_fehler"] = candidate_payload["fehler"]


class ABCDLoop:
    def __init__(self, bucket_count=8):
        self.table = IPCHashLookup(bucket_count=bucket_count)
        self.alpha = Alpha()
        self.bravo = Bravo(self.table)
        self.charlie = Charlie()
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
        self.state["history"].append({"tick": self.state["tick"], "bit": bit, "target_id": raw_input["target_id"]})
        return bit, candidate_payload


def test_treffer_bit1():
    print("[1] Registriertes Ziel -> BIT=1, UPDATED, korrektes Objekt gebunden...")
    loop = ABCDLoop()
    loop.table.register(42, {"name": "ALPHA-PROC"})
    bit, ergebnis = loop.step({"target_id": 42})
    assert bit == 1, f"Erwartet BIT=1, war {bit}"
    assert loop.state["status"] == "UPDATED"
    assert ergebnis["objekt"]["name"] == "ALPHA-PROC"
    print(f"    -> OK: BIT=1, STATUS=UPDATED, Objekt={ergebnis['objekt']}")


def test_unbekannte_id_bit0_reset():
    print("[2] Unbekannte Ziel-ID -> BIT=0, STATUS=CLEAN, keine Bindung...")
    loop = ABCDLoop()
    loop.table.register(1, {"name": "X"})
    bit, ergebnis = loop.step({"target_id": 999})
    assert bit == 0, f"Erwartet BIT=0, war {bit}"
    assert loop.state["status"] == "CLEAN"
    assert loop.state["data"] is None
    print(f"    -> OK: BIT=0, STATUS=CLEAN, Fehler='{loop.state['letzter_fehler']}'")


def test_hash_kollision_beide_korrekt():
    print("[3] Zwei IDs im selben Bucket (Kollision) -> beide einzeln BIT=1 mit korrektem Objekt...")
    loop = ABCDLoop(bucket_count=4)
    assert loop.table._hash_bucket(5) == loop.table._hash_bucket(9), "Testaufbau: keine echte Kollision"
    loop.table.register(5, {"id": 5})
    loop.table.register(9, {"id": 9})
    bit5, erg5 = loop.step({"target_id": 5})
    bit9, erg9 = loop.step({"target_id": 9})
    assert bit5 == 1 and erg5["objekt"]["id"] == 5
    assert bit9 == 1 and erg9["objekt"]["id"] == 9
    print(f"    -> OK: Kollision aufgeloest, ID 5 -> {erg5['objekt']}, ID 9 -> {erg9['objekt']}")


def test_deterministische_wiederholung():
    print("[4] Fuenf identische Lookups derselben ID -> immer BIT=1, immer dasselbe Objekt...")
    loop = ABCDLoop()
    ziel = {"name": "BRAVO-PROC"}
    loop.table.register(7, ziel)
    for i in range(5):
        bit, ergebnis = loop.step({"target_id": 7})
        assert bit == 1
        assert ergebnis["objekt"] is ziel
    assert loop.state["tick"] == 5
    print(f"    -> OK: 5/5 deterministisch BIT=1, tick={loop.state['tick']}")


def main():
    print("=== ZTI ABCD-KERN SMOKE TEST: IPC-Hash-Lookup (MyOS ipc.c::find_proc_unlocked ueber ABCD.yaml) ===")
    test_treffer_bit1()
    test_unbekannte_id_bit0_reset()
    test_hash_kollision_beide_korrekt()
    test_deterministische_wiederholung()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
