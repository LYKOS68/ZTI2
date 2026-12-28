import sys
import os
import tempfile
import shutil

# --- ABCD-Kern (01_spezifikationen/ABCD.yaml) auf MyOS capability.c-Vertrag angewendet ---
# anker: ALPHA=Z(erfassen), BRAVO=T(umformen), CHARLIE=I(anweisen), DELTA=S(entscheiden)
# Realer Vertrag (verifiziert 2026-09-21, capability.c::cap_allows_path):
#   if (!(cap->flags & flag)) return 0;
#   for allowed in allowed_paths: strncmp-Praefix + Grenze ('\0' oder '/') -> 1, sonst 0
# CHARLIE fuehrt hier bewusst NICHT die Ausfuehrung durch (wie bei Object/Queue), sondern nur
# die Capability-/Pfad-PRUEFUNG - der echte Dateizugriff geschieht erst in DELTA.apply(),
# analog zur realen Trennung "Recht pruefen, dann erst zugreifen" (Freigabe Roman).

CAP_FS_READ = 1
CAP_FS_WRITE = 2


class CapabilityToken:
    def __init__(self, name, flags, allowed_paths):
        self.name = name
        self.flags = flags
        self.allowed_paths = allowed_paths


def cap_allows_path(cap, path, flag):
    """1:1 Nachbau der realen Boundary-Matching-Logik aus capability.c."""
    if not (cap.flags & flag):
        return False, f"'{cap.name}' verweigert: kein {'READ' if flag == CAP_FS_READ else 'WRITE'}-Flag"
    for allowed in cap.allowed_paths:
        if not allowed:
            continue
        if path.startswith(allowed) and (len(path) == len(allowed) or path[len(allowed)] in ("/", os.sep)):
            return True, None
    return False, f"'{cap.name}' verweigert: Pfad '{path}' nicht erlaubt"


# --- ALPHA: Z, erfassen ---
class Alpha:
    def process(self, raw_input, state):
        return {"op": raw_input["op"], "path": raw_input["path"], "daten": raw_input.get("daten")}


# --- BRAVO: T, umformen - formt zur konkreten Dienstanforderung (noch kein Zugriff) ---
class Bravo:
    def process(self, payload_1, state):
        flag = CAP_FS_READ if payload_1["op"] == "READ" else CAP_FS_WRITE
        return {**payload_1, "flag": flag}


# --- CHARLIE: I, anweisen - prueft Capability-Token UND Pfadgrenze (real, nicht simuliert) ---
class Charlie:
    def __init__(self, cap_token: CapabilityToken):
        self.cap_token = cap_token

    def process(self, payload_2, state):
        erlaubt, fehler = cap_allows_path(self.cap_token, payload_2["path"], payload_2["flag"])
        return {**payload_2, "gueltig": erlaubt, "fehler": fehler}


# --- DELTA: S, entscheiden - Synthese, Bit-Gate, ECHTER Dateizugriff nur bei BIT=1 ---
class Delta:
    def synthesize(self, candidate_payload, state):
        return 1 if candidate_payload["gueltig"] else 0

    def apply(self, candidate_payload, state):
        """Echter Dateizugriff - nur hier, nur nach bestandenem Gate."""
        if candidate_payload["op"] == "READ":
            with open(candidate_payload["path"], "r", encoding="utf-8") as f:
                ergebnis = f.read()
        else:
            with open(candidate_payload["path"], "w", encoding="utf-8") as f:
                f.write(candidate_payload["daten"])
            ergebnis = f"geschrieben: {len(candidate_payload['daten'])} Zeichen"
        state["data"] = {**candidate_payload, "ergebnis": ergebnis}
        state["status"] = "UPDATED"

    def reset(self, state, candidate_payload):
        """Kein Dateizugriff - Zustand explizit CLEAN, Fehler sichtbar."""
        state["data"] = None
        state["status"] = "CLEAN"
        state["letzter_fehler"] = candidate_payload["fehler"]


class ABCDLoop:
    def __init__(self, cap_token: CapabilityToken):
        self.alpha = Alpha()
        self.bravo = Bravo()
        self.charlie = Charlie(cap_token)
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
        self.state["history"].append({"tick": self.state["tick"], "bit": bit, "op": raw_input["op"]})
        return bit, candidate_payload


def setup_sandbox():
    """Reale Verzeichnisstruktur: erlaubter Bereich + Bereich AUSSERHALB der Capability."""
    root = tempfile.mkdtemp(prefix="zti_cap_")
    erlaubt_dir = os.path.join(root, "erlaubt")
    verboten_dir = os.path.join(root, "verboten")
    os.makedirs(erlaubt_dir)
    os.makedirs(verboten_dir)
    with open(os.path.join(verboten_dir, "geheim.txt"), "w", encoding="utf-8") as f:
        f.write("darf nicht gelesen werden")
    return root, erlaubt_dir, verboten_dir


def test_erlaubtes_lesen_bit1():
    print("[1] READ innerhalb der Capability-Pfadgrenze -> BIT=1, echter Dateiinhalt gelesen...")
    root, erlaubt_dir, verboten_dir = setup_sandbox()
    try:
        pfad = os.path.join(erlaubt_dir, "daten.txt")
        with open(pfad, "w", encoding="utf-8") as f:
            f.write("echte nutzdaten")
        cap = CapabilityToken("worker-1", CAP_FS_READ, [erlaubt_dir])
        loop = ABCDLoop(cap)
        bit, ergebnis = loop.step({"op": "READ", "path": pfad})
        assert bit == 1, f"Erwartet BIT=1, war {bit}"
        assert loop.state["status"] == "UPDATED"
        assert loop.state["data"]["ergebnis"] == "echte nutzdaten"
        print(f"    -> OK: BIT=1, STATUS=UPDATED, real gelesen: '{loop.state['data']['ergebnis']}'")
    finally:
        shutil.rmtree(root)


def test_verweigertes_lesen_ausserhalb_pfadgrenze_bit0():
    print("[2] READ AUSSERHALB der Capability-Pfadgrenze -> BIT=0, STATUS=CLEAN, kein Zugriff...")
    root, erlaubt_dir, verboten_dir = setup_sandbox()
    try:
        pfad = os.path.join(verboten_dir, "geheim.txt")
        cap = CapabilityToken("worker-1", CAP_FS_READ, [erlaubt_dir])  # verboten_dir NICHT erlaubt
        loop = ABCDLoop(cap)
        bit, ergebnis = loop.step({"op": "READ", "path": pfad})
        assert bit == 0, f"Erwartet BIT=0, war {bit}"
        assert loop.state["status"] == "CLEAN", f"Status war {loop.state['status']}"
        assert loop.state["data"] is None, "Bei BIT=0 darf kein Dateizugriff stattgefunden haben"
        assert "nicht erlaubt" in loop.state["letzter_fehler"]
        print(f"    -> OK: BIT=0, STATUS=CLEAN, kein Zugriff, Fehler='{loop.state['letzter_fehler']}'")
    finally:
        shutil.rmtree(root)


def test_erlaubtes_schreiben_bit1():
    print("[3] WRITE innerhalb der Capability-Pfadgrenze -> BIT=1, echte Datei geschrieben...")
    root, erlaubt_dir, verboten_dir = setup_sandbox()
    try:
        pfad = os.path.join(erlaubt_dir, "neu.txt")
        cap = CapabilityToken("worker-2", CAP_FS_WRITE, [erlaubt_dir])
        loop = ABCDLoop(cap)
        bit, ergebnis = loop.step({"op": "WRITE", "path": pfad, "daten": "neuer inhalt"})
        assert bit == 1, f"Erwartet BIT=1, war {bit}"
        assert loop.state["status"] == "UPDATED"
        with open(pfad, "r", encoding="utf-8") as f:
            real_geschrieben = f.read()
        assert real_geschrieben == "neuer inhalt", f"Datei enthaelt: {real_geschrieben}"
        print(f"    -> OK: BIT=1, real auf Platte geschrieben und zurueckgelesen: '{real_geschrieben}'")
    finally:
        shutil.rmtree(root)


def test_fehlendes_flag_verweigert_bit0():
    print("[4] Token OHNE CAP_FS_WRITE-Flag versucht WRITE -> BIT=0 (Flag-Check, nicht nur Pfad)...")
    root, erlaubt_dir, verboten_dir = setup_sandbox()
    try:
        pfad = os.path.join(erlaubt_dir, "verboten_geschrieben.txt")
        cap = CapabilityToken("worker-3", CAP_FS_READ, [erlaubt_dir])  # nur READ-Flag, kein WRITE
        loop = ABCDLoop(cap)
        bit, ergebnis = loop.step({"op": "WRITE", "path": pfad, "daten": "x"})
        assert bit == 0, f"Erwartet BIT=0, war {bit}"
        assert not os.path.exists(pfad), "Datei haette NICHT erstellt werden duerfen"
        assert "kein WRITE-Flag" in loop.state["letzter_fehler"]
        print(f"    -> OK: BIT=0, kein Flag -> kein Zugriff, Datei existiert nicht: {loop.state['letzter_fehler']}")
    finally:
        shutil.rmtree(root)


def test_deterministische_wiederholung():
    print("[5] Fuenf identische erlaubte READs -> immer BIT=1, immer derselbe Inhalt...")
    root, erlaubt_dir, verboten_dir = setup_sandbox()
    try:
        pfad = os.path.join(erlaubt_dir, "stabil.txt")
        with open(pfad, "w", encoding="utf-8") as f:
            f.write("stabiler inhalt")
        cap = CapabilityToken("worker-4", CAP_FS_READ, [erlaubt_dir])
        loop = ABCDLoop(cap)
        for _ in range(5):
            bit, ergebnis = loop.step({"op": "READ", "path": pfad})
            assert bit == 1
            assert loop.state["data"]["ergebnis"] == "stabiler inhalt"
        assert loop.state["tick"] == 5
        print(f"    -> OK: 5/5 deterministisch BIT=1, tick={loop.state['tick']}")
    finally:
        shutil.rmtree(root)


def main():
    print("=== ZTI ABCD-KERN SMOKE TEST: Capability/Dateizugriff (MyOS capability.c-Vertrag, real FS) ===")
    test_erlaubtes_lesen_bit1()
    test_verweigertes_lesen_ausserhalb_pfadgrenze_bit0()
    test_erlaubtes_schreiben_bit1()
    test_fehlendes_flag_verweigert_bit0()
    test_deterministische_wiederholung()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
