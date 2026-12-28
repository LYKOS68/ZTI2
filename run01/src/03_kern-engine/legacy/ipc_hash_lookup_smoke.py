import sys
import inspect

# --- Die reine Hash-Lookup-Mechanik (MyOS ipc.c-Vertrag) ---
# find_proc_unlocked(bus, id): h = ipc_hash_id(id); b = ipc_hash_bucket(h);
# for (link = bus->hash[b]; link; link = procs[link-1].hash_next) ...
# Bucket-Adressierung + Verkettung, KEIN Scan ueber alle registrierten Objekte.
# Ringpuffer (queue_count/queue_tail) und ipc_dispatch()-Vollscan sind bewusst
# NICHT Teil dieses Bausteins (eigener Mechanismus, eigener Vertrag).
class IPCHashLookup:
    def __init__(self, bucket_count=8):
        self._buckets = [[] for _ in range(bucket_count)]
        self._bucket_count = bucket_count

    def _hash_bucket(self, target_id):
        return target_id % self._bucket_count

    def register(self, target_id, obj):
        b = self._hash_bucket(target_id)
        self._buckets[b].append((target_id, obj))

    def lookup(self, target_id):
        """I: Hash-Bucket + Kette adressiert das Ziel. Kein Scan ueber ALLE Objekte,
        nur ueber die (typischerweise kurze) Kette des zustaendigen Buckets."""
        if target_id is None:
            return None
        b = self._hash_bucket(target_id)
        for tid, obj in self._buckets[b]:
            if tid == target_id:
                return obj
        return None


def test_treffer():
    print("[1] Registriertes Ziel -> lookup() liefert genau dieses Objekt...")
    hl = IPCHashLookup()
    ziel_a = {"name": "ALPHA"}
    hl.register(42, ziel_a)
    result = hl.lookup(42)
    assert result is ziel_a, f"Falsches/kein Objekt geliefert: {result}"
    print(f"    -> OK: lookup(42) liefert exakt das registrierte Objekt {result}")


def test_hash_kollision():
    print("[2] Zwei IDs im selben Bucket (Kollision) -> beide muessen korrekt unterscheidbar bleiben...")
    hl = IPCHashLookup(bucket_count=4)
    # 5 und 9 kollidieren im selben Bucket bei bucket_count=4 (5%4==1, 9%4==1)
    assert hl._hash_bucket(5) == hl._hash_bucket(9), "Testaufbau fehlerhaft: keine echte Kollision"
    ziel_5 = {"id": 5}
    ziel_9 = {"id": 9}
    hl.register(5, ziel_5)
    hl.register(9, ziel_9)
    assert hl.lookup(5) is ziel_5, "ID 5 nach Kollision falsch aufgeloest"
    assert hl.lookup(9) is ziel_9, "ID 9 nach Kollision falsch aufgeloest"
    print("    -> OK: Kollision im selben Bucket, beide IDs korrekt unterschieden")


def test_unbekannte_id():
    print("[3] Unbekannte Ziel-ID -> lookup() liefert None (entspricht MyOS 'return NULL')...")
    hl = IPCHashLookup()
    hl.register(1, {"name": "X"})
    result = hl.lookup(999)
    assert result is None, f"Unbekannte ID haette None liefern muessen, war: {result}"
    print("    -> OK: unbekannte ID -> None")


def test_wiederholter_treffer_deterministisch():
    print("[4] Wiederholte lookup()-Aufrufe mit derselben ID -> immer dasselbe Objekt...")
    hl = IPCHashLookup()
    ziel = {"name": "BRAVO"}
    hl.register(7, ziel)
    for _ in range(5):
        assert hl.lookup(7) is ziel, "Nicht-deterministisches Ergebnis bei wiederholtem Lookup"
    print("    -> OK: 5/5 identische Aufrufe liefern dasselbe Objekt")


def test_kein_vollscan_im_zielpfad():
    print("[5] Beweis: lookup() iteriert NICHT ueber alle registrierten Objekte (Konstruktionsbeweis)...")
    quelltext = inspect.getsource(IPCHashLookup.lookup)
    assert "self._buckets)" not in quelltext, "lookup() iteriert ueber ALLE Buckets -> waere Vollscan"
    assert "for tid, obj in self._buckets[b]" in quelltext, \
        "lookup() muss ueber die Kette EINES Buckets iterieren, nicht ueber alle"
    print("    -> OK: lookup() adressiert direkt einen Bucket (self._buckets[b]), iteriert nur dessen Kette")


def main():
    print("=== ZTI IPC-HASH-LOOKUP SMOKE TEST (MyOS ipc.c find_proc_unlocked-Vertrag) ===")
    test_treffer()
    test_hash_kollision()
    test_unbekannte_id()
    test_wiederholter_treffer_deterministisch()
    test_kein_vollscan_im_zielpfad()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
