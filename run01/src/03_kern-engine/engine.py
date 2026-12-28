import queue
import threading
import time
import sys

# ---------------------------------------------------------
# Kern-Mechanik: IPC Bus + WaitBlock Motor (MyOS-Blaupause)
# ---------------------------------------------------------
class IPCBus:
    def __init__(self):
        self.procs = {}
        # Der globale Lock und die Condition-Variable für den Motor
        self.lock = threading.Lock()
        self.condition = threading.Condition(self.lock)
        self.stopped = False

    def register(self, proc_id, handler, cap_level):
        with self.lock:
            self.procs[proc_id] = {
                "queue": queue.Queue(maxsize=64),
                "handler": handler,
                "cap_level": cap_level
            }

    def has_pending_messages(self):
        # Der Aufrufer hält self.lock (über self.condition)
        for proc in self.procs.values():
            if not proc["queue"].empty():
                return True
        return False

    def post(self, sender_id, target_id, message, sender_cap):
        """Asynchrone Übergabe mit Capability-Check am Tor + echtem Wake."""
        with self.condition:
            if target_id not in self.procs:
                return False
            
            # Capability Check (VETO blockt, bevor Queue berührt wird)
            target_cap = self.procs[target_id]["cap_level"]
            if sender_cap < target_cap:
                print(f"[IPC-GATE] VETO: '{sender_id}' -> '{target_id}' abgelehnt. "
                      f"(Level {sender_cap} < {target_cap}) | Msg: {message}")
                return False
                
            try:
                # 1. Nachricht in Queue legen
                self.procs[target_id]["queue"].put_nowait((sender_id, message))
                print(f"[IPC-POST] '{sender_id}' -> '{target_id}' zugestellt.")
                
                # 2. Zustand hat sich sichtbar verändert -> Wake senden
                self.condition.notify() 
                return True
            except queue.Full:
                return False

    def dispatch(self, proc_id):
        """Einzelner gezielter Dispatch."""
        if proc_id not in self.procs:
            return 0
        proc = self.procs[proc_id]
        count = 0
        while not proc["queue"].empty():
            try:
                sender, msg = proc["queue"].get_nowait()
                # Aufruf außerhalb des Locks
                proc["handler"](sender, msg)
                count += 1
            except queue.Empty:
                break
        return count

    def pump_once(self):
        """Zieht über alle Warteschlangen und verarbeitet alle liegenden Nachrichten."""
        dispatched = 0
        # Snapshot der Keys innerhalb des Locks
        with self.lock:
            proc_ids = list(self.procs.keys())
            
        # Dispatch selbst passiert ohne globalen Bus-Lock, um Deadlocks
        # zu vermeiden, falls Handlers wieder post() aufrufen.
        for proc_id in proc_ids:
            dispatched += self.dispatch(proc_id)
        return dispatched

    def run_loop(self):
        """Der permanente blockierende Motor."""
        print("[ENGINE-MOTOR] Starte permanenten Event-Loop...")
        while True:
            # 1. Condition/Lock betreten
            with self.condition:
                # Solange Zustand == "Leere Queue", blockiere ressourcenfrei
                while not self.has_pending_messages():
                    if self.stopped:
                        print("[ENGINE-MOTOR] Stop-Signal empfangen. Beende Motor.")
                        return
                        
                    print("[ENGINE-MOTOR] Queue leer. WAIT (0% CPU)...")
                    # Gibt Lock frei und wartet
                    self.condition.wait()
                    
                    print("[ENGINE-MOTOR] WAKE-Signal empfangen! Führe Pre-Wake-Check durch...")
                    if not self.has_pending_messages() and not self.stopped:
                        print("[ENGINE-MOTOR] Pre-Wake-Check FAILED (False Wakeup). Ignoriere Signal.")
                        
                if self.stopped:
                    return
                print("[ENGINE-MOTOR] Pre-Wake-Check PASS. Verlasse WAIT.")
            
            # 2. Condition-Block verlassen -> Wir haben jetzt Messages. 
            # Führe pump aus, während Lock freigegeben ist.
            count = self.pump_once()
            print(f"--- [PUMP] {count} Nachrichten verarbeitet ---")

    def stop(self):
        with self.condition:
            self.stopped = True
            self.condition.notify_all()

    def trigger_false_wakeup(self):
        with self.condition:
            print("[SYSTEM] Sende absichtliches False-Wakeup-Signal...")
            self.condition.notify_all()

bus = IPCBus()

# ---------------------------------------------------------
# ZTI Pipeline Akteure
# ---------------------------------------------------------

def alpha_handler(sender, msg):
    print(f"  [ALPHA | S1] Empfange Input von {sender}: '{msg['data']}'")
    print(f"  [ALPHA | S1] Erfasse Material und übergebe an Bravo...")
    bus.post("ALPHA", "BRAVO", {"task": "build", "data": msg["data"]}, sender_cap=1)

def bravo_handler(sender, msg):
    print(f"  [BRAVO | S3] Baue Code für '{msg['data']}'...")
    print(f"  [BRAVO | S3] Umsetzung fertig, übergebe an Charlie zur Revision...")
    bus.post("BRAVO", "CHARLIE", {"task": "audit", "data": "fertiges_artefakt"}, sender_cap=1)

def charlie_handler(sender, msg):
    print(f"  [CHARLIE| S4] Prüfe Artefakt '{msg['data']}' auf Invarianten...")
    print(f"  [CHARLIE| S4] Audit BESTANDEN. Beantrage Bindung bei Delta...")
    bus.post("CHARLIE", "DELTA", {"task": "commit", "data": msg["data"]}, sender_cap=3)

def delta_handler(sender, msg):
    print(f"  [DELTA | S5] Führe Synthese aus für '{msg['data']}'...")
    if msg.get("illegal"):
        print(f"  [DELTA | S5] FEHLER! Infiltration erkannt. (Sollte nie passieren)")
    else:
        print(f"  [DELTA | S5] 1-BIT GATE: COMMIT. Zustand gebunden (STATE = UPDATED).")


def main():
    print("=== ZTI ENGINE: WaitBlock + Pump Integration ===")
    
    bus.register("ALPHA", alpha_handler, cap_level=1)
    bus.register("BRAVO", bravo_handler, cap_level=1)
    bus.register("CHARLIE", charlie_handler, cap_level=1)
    bus.register("DELTA", delta_handler, cap_level=3)

    # Motor in einem isolierten Thread starten
    motor_thread = threading.Thread(target=bus.run_loop)
    motor_thread.start()
    
    # 1. Sicherstellen, dass Motor im WAIT ankommt
    time.sleep(0.2)
    
    # 2. Test auf False Wakeup
    print("\n--- TESTLAUF 1: False Wakeup ---")
    bus.trigger_false_wakeup()
    time.sleep(0.2)
    
    # 3. Test reguläre Pipeline (Erzeugt echtes POST und Wakeup)
    print("\n--- TESTLAUF 2: Regulärer ZTI 3+1 Ablauf (Echtes POST) ---")
    bus.post("SYSTEM", "ALPHA", {"task": "init", "data": "Chronologie prüfen"}, sender_cap=3)
    
    # Warten, bis die Pipeline durch ist
    time.sleep(0.2)
    
    # 4. Capability VETO Test
    print("\n--- TESTLAUF 3: Illegaler Zugriff (VETO) ---")
    # Veto erzeugt kein Queue-Eintrag, also wird der Motor nicht aktiv
    bus.post("BRAVO", "DELTA", {"illegal": True, "data": "Schadcode"}, sender_cap=1)
    time.sleep(0.2)
    
    # Motor stoppen
    print("\n[SYSTEM] Beende Engine...")
    bus.stop()
    motor_thread.join()
    
    print("=== ENGINE LAUF BEENDET ===")
    return 0

if __name__ == "__main__":
    sys.exit(main())
