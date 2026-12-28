import threading
import time
import sys

# --- Die reine Message-Queue-Mechanik (MyOS-myqueue-Stil) ---
# Lane/Prioritaet/Filter-Selektion statt reinem FIFO.
# post() ordnet ein, peek_select() liest ohne Entfernen, wait_select()
# blockiert ressourcenfrei bis ein passender Slot existiert.
class MyQueue:
    def __init__(self, maxsize=64):
        self._messages = []
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._maxsize = maxsize
        self.dropped = 0

    def post(self, data, lane=0, priority=0, filter_stage=0):
        """Nachricht einordnen. Bei voller Queue: DROP, messbar ueber self.dropped."""
        with self._cond:
            if len(self._messages) >= self._maxsize:
                self.dropped += 1
                return False
            self._messages.append({
                "data": data, "lane": lane, "priority": priority,
                "filter_stage": filter_stage
            })
            self._cond.notify_all()
            return True

    def _find_match_locked(self, lane=None, filter_stage=None):
        """Sucht den Slot mit hoechster Prioritaet, der die Kriterien erfuellt.
        Muss unter self._lock aufgerufen werden."""
        best_idx, best_prio = None, None
        for i, m in enumerate(self._messages):
            if lane is not None and m["lane"] != lane:
                continue
            if filter_stage is not None and m["filter_stage"] != filter_stage:
                continue
            if best_prio is None or m["priority"] > best_prio:
                best_idx, best_prio = i, m["priority"]
        return best_idx

    def peek_select(self, lane=None, filter_stage=None):
        """Liest den passenden Slot, OHNE ihn zu entfernen."""
        with self._lock:
            idx = self._find_match_locked(lane, filter_stage)
            if idx is None:
                return None
            return dict(self._messages[idx])

    def wait_select(self, lane=None, filter_stage=None, timeout=None):
        """Blockiert ressourcenfrei, bis ein passender Slot existiert, entfernt ihn dann."""
        with self._cond:
            idx = self._find_match_locked(lane, filter_stage)
            while idx is None:
                if not self._cond.wait(timeout=timeout):
                    return None  # Timeout, kein Treffer
                idx = self._find_match_locked(lane, filter_stage)
            return self._messages.pop(idx)


def test_post_and_full_drop():
    print("[1] Queue mit maxsize=2 fuellen und DROP bei Ueberlauf pruefen...")
    q = MyQueue(maxsize=2)
    assert q.post("A", lane=1, priority=1) is True
    assert q.post("B", lane=1, priority=5) is True
    assert q.post("C", lane=1, priority=9) is False, "3. Post haette DROP sein muessen"
    assert q.dropped == 1, f"dropped sollte 1 sein, ist {q.dropped}"
    print(f"    -> OK: 2 zugestellt, 1 DROP (dropped={q.dropped})")


def test_peek_does_not_remove():
    print("[2] peek_select() darf die Queue NICHT veraendern...")
    q = MyQueue()
    q.post("low", lane=1, priority=1)
    q.post("high", lane=1, priority=9)
    before = len(q._messages)
    result = q.peek_select(lane=1)
    after = len(q._messages)
    assert result["data"] == "high", f"Prioritaets-Selektion falsch: {result}"
    assert before == after, "peek_select hat die Queue veraendert"
    print(f"    -> OK: peek liefert '{result['data']}' (hoechste Prioritaet), Queue-Laenge unveraendert ({before}=={after})")


def test_wait_blocks_without_match():
    print("[3] wait_select() OHNE Treffer -> muss blockieren (Timeout-Beweis)...")
    q = MyQueue()
    start = time.time()
    result = q.wait_select(lane=99, timeout=0.4)
    elapsed = time.time() - start
    assert result is None, "wait_select haette bei fehlendem Treffer None liefern muessen"
    assert elapsed >= 0.35, f"wait_select ist zu frueh zurueckgekehrt ({elapsed:.2f}s) -> kein echtes Blockieren"
    print(f"    -> OK: kein Treffer, nach {elapsed:.2f}s blockierend mit Timeout zurueckgekehrt")


def test_wait_resolves_on_matching_post():
    print("[4] wait_select() wartet, passende Nachricht wird nachtraeglich gepostet -> muss aufwachen...")
    q = MyQueue()
    result_holder = {}

    def waiter():
        result_holder["msg"] = q.wait_select(lane=7, filter_stage=2, timeout=2.0)

    t = threading.Thread(target=waiter)
    t.start()
    time.sleep(0.3)  # sicherstellen, dass der Waiter im WAIT ist
    assert t.is_alive(), "Waiter haette noch blockieren muessen (kein Treffer gepostet)"

    # Falsche Nachricht zuerst (falscher filter_stage) -> darf NICHT wecken
    q.post("falsch", lane=7, filter_stage=1, priority=1)
    time.sleep(0.2)
    assert t.is_alive(), "Waiter ist auf eine nicht passende Nachricht aufgewacht"

    # Passende Nachricht -> muss wecken
    q.post("richtig", lane=7, filter_stage=2, priority=1)
    t.join(timeout=2.0)
    assert not t.is_alive(), "Waiter ist nach passendem POST nicht aufgewacht"
    assert result_holder["msg"]["data"] == "richtig", f"Falsche Nachricht erhalten: {result_holder['msg']}"
    print(f"    -> OK: Waiter ignorierte nicht-passende Nachricht, wachte erst bei Treffer auf: '{result_holder['msg']['data']}'")


def main():
    print("=== ZTI QUEUE SMOKE TEST (MyOS myqueue-Vertrag) ===")
    test_post_and_full_drop()
    test_peek_does_not_remove()
    test_wait_blocks_without_match()
    test_wait_resolves_on_matching_post()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
