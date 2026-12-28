import queue
import threading
import sys

# --- Die reine IPC-Mechanik (MyOS-Stil) ---
# Entkoppelt, asynchrone Queues, OS (Bus) als Postbote.
# Capability-Check passiert einmal am Eintrittstor.
class IPCBus:
    def __init__(self):
        self.procs = {}  # proc_id -> { queue, handler, cap_level }
        self.lock = threading.Lock()

    def register(self, proc_id, handler, cap_level):
        with self.lock:
            self.procs[proc_id] = {
                "queue": queue.Queue(maxsize=64),
                "handler": handler,
                "cap_level": cap_level
            }
            print(f"[BUS] Registriert: {proc_id} (Schutz-Level: {cap_level})")

    def post(self, sender_id, target_id, message, sender_cap):
        with self.lock:
            if target_id not in self.procs:
                return False
            
            # Invariante 1: Berechtigungsprüfung vor dem Enqueuing
            target_cap = self.procs[target_id]["cap_level"]
            if sender_cap < target_cap:
                print(f"[BUS] DENIED (Rechte fehlen): {sender_id} -> {target_id} | Msg: '{message}'")
                return False
                
            # Invariante 2: Asynchrone, entkoppelte Übergabe (ohne Warten auf Verarbeitung)
            try:
                self.procs[target_id]["queue"].put_nowait((sender_id, message))
                print(f"[BUS] POST (Zugelassen): {sender_id} -> {target_id} | Msg: '{message}'")
                return True
            except queue.Full:
                return False

    def dispatch(self, proc_id):
        # Invariante 3: Zustellung erfolgt unabhängig vom Absender
        if proc_id not in self.procs:
            return
        proc = self.procs[proc_id]
        
        while not proc["queue"].empty():
            try:
                sender, msg = proc["queue"].get_nowait()
                # Handler-Aufruf außerhalb des Bus-Locks
                proc["handler"](sender, msg)
            except queue.Empty:
                break

# --- ZTI Operatoren ---
def alpha_handler(sender, msg):
    print(f"[ALPHA] Verarbeite Nachricht von {sender}: {msg}")

def bravo_handler(sender, msg):
    print(f"[BRAVO] Verarbeite Nachricht von {sender}: {msg}")

def delta_handler(sender, msg):
    print(f"[DELTA] Verarbeite Nachricht von {sender}: {msg}")


def main():
    print("[MAIN] Starte ZTI IPC Smoke Test (Sektions-Übergabe)")
    bus = IPCBus()
    
    # 1. ZTI-Operatoren registrieren (mit simulierten ZTI-Gate-Leveln)
    bus.register("ALPHA", alpha_handler, cap_level=1)
    bus.register("BRAVO", bravo_handler, cap_level=1)
    bus.register("DELTA", delta_handler, cap_level=2) # Delta ist der Wächter (höheres Level)
    
    print("\n--- Testphase: Nachrichten senden (Post) ---")
    
    # Test 1: Reguläre Übergabe S1 -> S2 (Erlaubt)
    bus.post("ALPHA", "BRAVO", "Material erfasst. Start S2.", sender_cap=1)
    
    # Test 2: Bravo versucht Delta zu manipulieren (Verboten! Delta hat Level 2, Bravo Level 1)
    bus.post("BRAVO", "DELTA", "Überschreibe Gate-Entscheidung!", sender_cap=1)
    
    # Test 3: Delta sendet ein Veto an Alpha (Erlaubt, da 2 >= 1)
    bus.post("DELTA", "ALPHA", "Invariante verletzt. RESET.", sender_cap=2)
    
    print("\n--- Testphase: Verarbeitung (Dispatch) ---")
    bus.dispatch("ALPHA")
    bus.dispatch("BRAVO")
    bus.dispatch("DELTA")
    
    print("\n[MAIN] ZTI IPC PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
