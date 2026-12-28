import threading
import time
import sys

# Expliziter Zustand
state = {
    "status": "SLEEP"
}

# Invariante erzwingen: Condition Variable für ressourcenfreies Warten
state_lock = threading.Lock()
state_cond = threading.Condition(state_lock)

def chrono_loop():
    print("[CHRONO] Starte. Gehe in WaitBlock...")
    
    with state_cond:
        while True:
            # Pre-Wake-Check / Spurious Wakeup Schutz
            if state["status"] == "WAKE":
                print("[CHRONO] Pre-Wake-Check PASS. Status ist WAKE.")
                break
            
            print("[CHRONO] Warte auf Signal (0% CPU)...")
            # wait() gibt den Lock frei und blockiert ressourcenfrei auf OS-Ebene
            state_cond.wait() 
            
            # Hier wachen wir nach einem notify() auf
            print("[CHRONO] Aufgewacht! Führe Pre-Wake-Check durch...")
            if state["status"] == "SLEEP":
                print("[CHRONO] False Wakeup erkannt (Status immer noch SLEEP). Ignoriere Signal.")
                
    print("[CHRONO] Mechanik greift. Ausführung fortgesetzt.")

def trigger_false_wakeup():
    print("[TRIGGER] Sende False Wakeup Signal (ändere Status NICHT)...")
    with state_cond:
        # Ein "blindes" Signal wird gesendet, ohne dass sich die Invariante erfüllt hat
        state_cond.notify_all()

def trigger_real_wakeup():
    print("[TRIGGER] Ändere Status auf WAKE und sende Signal...")
    with state_cond:
        state["status"] = "WAKE"
        state_cond.notify_all()

def main():
    print("[MAIN] Starte ZTI WaitBlock Smoke Test")
    
    # 1. Starte den wartenden ZTI-Akteur isoliert
    worker = threading.Thread(target=chrono_loop)
    worker.start()
    
    # Kurze Pause, damit der Worker sicher im WaitBlock ankommt
    time.sleep(0.5)
    
    # 2. Beweis 3: False Wakeup Test
    trigger_false_wakeup()
    
    time.sleep(0.5)
    
    # 3. Beweis 2: Echter Trigger
    trigger_real_wakeup()
    
    worker.join()
    print("[MAIN] ZTI WaitBlock PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
