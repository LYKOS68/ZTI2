import threading
import time

class MinimalWaitBlock:
    def __init__(self):
        self._condition = threading.Condition()
        self.status = "SLEEP"
        self.wakeup_count = 0  # To measure spurious/false wakeups

    def wait_for(self, target_status: str):
        """Blockiert ressourcenfrei, bis der Zielstatus erreicht ist."""
        with self._condition:
            while self.status != target_status:
                self.wakeup_count += 1
                self._condition.wait()  # Ressourcenfreier Suspend
            return True

    def set_status(self, new_status: str):
        """Aendert den Zustand und sendet ein blindes Signal."""
        with self._condition:
            self.status = new_status
            self._condition.notify_all()

    def signal_only(self):
        """Feuert ein Signal ohne Zustandsaenderung (Fuer False-Wakeup-Test)."""
        with self._condition:
            self._condition.notify_all()

def test_minimal_core():
    block = MinimalWaitBlock()
    start_time = time.time()
    
    def waiter():
        print("[Thread-A] Lege mich schlafen, warte auf 'WAKE'...")
        block.wait_for("WAKE")
        elapsed = time.time() - start_time
        print(f"[Thread-A] Aufgewacht! Status ist {block.status}. Zeit: {elapsed:.2f}s")
        print(f"[Thread-A] Interne Weck-Checks (inkl. False Wakeups): {block.wakeup_count}")

    # 1. Kleinsten funktionierenden Kern bauen (Thread A starten)
    t = threading.Thread(target=waiter)
    t.start()
    
    # 2. Kurze Pause, um zu garantieren, dass A ruht
    time.sleep(0.5)
    
    # NEUER UNTERSCHIED: Ein falsches Wakeup (Spurious Wakeup) provozieren!
    print("[Thread-B] Sende BLINDES SIGNAL ohne Zustandsaenderung (False Wakeup)...")
    block.signal_only()
    
    # Erneut warten, um zu beweisen, dass A weiterlaeuft/schlaeft
    time.sleep(0.5)
    
    # 3. Echte Zustandsaenderung -> wecken
    print("[Thread-B] Aendere Zustand jetzt auf 'WAKE' und signalisiere...")
    block.set_status("WAKE")
    
    t.join()
    print("[Test] Erfolgreich durchlaufen.")

if __name__ == "__main__":
    test_minimal_core()
