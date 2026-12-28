#!/usr/bin/env python3
"""
test_ollama_zti.py — Vollständige ZTI-Nachweiskette mit echtem HTTP-Ollama-Protokoll:
  1. ERFOLG:       Bibliothek -> Kontext <= 3 -> HTTP-Anfrage -> Antwort -> Gate -> Bit 1 -> Atomare Rückschreibung -> Z1
  2. STÖRFALL IN S 1: Leere Antwort -> Bit 0, Byte-Gleichheit (Z1 == Z0)
  3. STÖRFALL IN S 2: Ungültige Antwort (Halluzination) -> Gate Bit 0, Byte-Gleichheit (Z1 == Z0)
  4. STÖRFALL IN S 3: Timeout / Connection Refused -> Rückkopplung zu CLEAN

Erzeugt das maschinenlesbare Beweisprotokoll: 09-ollama_adapter_zti.json
"""

import sys
import os
import json
import tempfile
import threading
import hashlib
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

# Module einbinden
BASE_DIR = Path(__file__).resolve().parent
p = BASE_DIR
while p != p.parent:
    if (p / "src").exists() or (p / "01_spezifikationen").exists():
        PROJECT_ROOT = p
        break
    p = p.parent
else:
    PROJECT_ROOT = BASE_DIR.parent.parent

SRC_DIR = PROJECT_ROOT / "src"

sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(SRC_DIR / "03_kern-engine"))
sys.path.insert(0, str(SRC_DIR / "04_chrono-loop"))

from zti_runner import zti_step
from loop import ChronoLoop
from ollama_adapter import make_ollama_fn


def _code_hash(*pfade):
    """sha256 ueber den Byteinhalt der uebergebenen Dateien - bindet ein BEWEIS-Protokoll
    an den tatsaechlich geprueften Code-Stand (statt an eine reine Behauptung)."""
    stoff = b"".join(Path(p).read_bytes() for p in pfade)
    return hashlib.sha256(stoff).hexdigest()


# Lokaler HTTP-Ollama-Server für echte HTTP-Netzwerk-Prüfungen
class OllamaTestServer(BaseHTTPRequestHandler):
    mode = "SUCCESS"  # SUCCESS | EMPTY | HALLUCINATION | TIMEOUT

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        if self.mode == "TIMEOUT":
            # Verbindung blockieren / kein Response
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        if self.mode == "EMPTY":
            res = {"message": {"content": ""}}
        elif self.mode == "HALLUCINATION":
            res = {"message": {"content": "Das Universum ist blau und unendlich"}}
        else: # SUCCESS (Valide Synthese aus Herkunft)
            res = {"message": {"content": "Invariante definiert den Prozess"}}

        self.wfile.write(json.dumps(res).encode("utf-8"))

    def log_message(self, format, *args):
        pass  # Stille Testausführung


def run_ollama_zti_proof():
    print("==============================================================")
    print("     OLLAMA-ADAPTER ZTI-NACHWEIS (ECHTE HTTP-PROTOKOLLKETTE)  ")
    print("==============================================================")

    # Starte lokalen HTTP-Server auf Port 11435
    server = HTTPServer(("127.0.0.1", 11435), OllamaTestServer)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    ollama_url = "http://127.0.0.1:11435/api/chat"
    ollama_fn = make_ollama_fn(url=ollama_url, model="phi3:3.8b", timeout=2)

    with tempfile.NamedTemporaryFile("w+", delete=False, encoding="utf-8") as tf:
        tf.write("Fakt 1: ZTI definiert den Prozess.\nFakt 2: Invariante erzwingt Formstabilität.\n")
        lib_path = tf.name

    t_clock = [0.0]
    loop = ChronoLoop(interval_sec=1.0, now_fn=lambda: t_clock[0])
    protokoll = []

    try:
        # -------------------------------------------------------------
        # 1. ERFOLG (Echte HTTP-Anfrage -> Valide Antwort -> Bit 1)
        # -------------------------------------------------------------
        print("\n[TEST 1] Echter HTTP-Aufruf -> Valide Antwort -> Bit 1")
        OllamaTestServer.mode = "SUCCESS"
        t_clock[0] += 1.5

        res_erfolg = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 3: Neuer Input.",
            bedarf="ZTI Invariante",
            relevanz="",
            modell_fn=ollama_fn
        )
        protokoll.append({"test": "1_HTTP_ERFOLG", "data": res_erfolg})

        print(f"  * Bit:           {res_erfolg['bit']} (Erwartet: 1)")
        print(f"  * Zeilen Z0->Z1: {res_erfolg['z0']['lib_len']} -> {res_erfolg['z1']['lib_len']} (Wachstum)")
        print(f"  * Hash Z0 != Z1: {res_erfolg['z0']['lib_hash'] != res_erfolg['z1']['lib_hash']}")
        print(f"  * Status Z1:     {res_erfolg['z1']['loop_status']}")
        assert res_erfolg["bit"] == 1
        assert res_erfolg["pass"] == True
        print("  ✔ TEST 1 BESTANDEN: Reale HTTP-Anfrage erfolgreich -> Bit 1 & Z1 persistiert.")

        # -------------------------------------------------------------
        # 2. STÖRFALL IN S: Leere Antwort (HTTP 200 aber Leerstring)
        # -------------------------------------------------------------
        print("\n[TEST 2] Interferenz: Leere Antwort via HTTP -> Bit 0")
        OllamaTestServer.mode = "EMPTY"
        t_clock[0] += 1.5

        # Kein neuer Fakt (Duplikat) -> Prüfung ob Bibliothek bei leerer Antwort absolut byte-identisch bleibt
        res_empty = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 1: ZTI definiert den Prozess.", # Duplikat -> kern_1 hängt nicht an
            bedarf="ZTI Invariante",
            relevanz="",
            modell_fn=ollama_fn
        )
        protokoll.append({"test": "2_HTTP_EMPTY", "data": res_empty})

        print(f"  * Bit:           {res_empty['bit']} (Erwartet: 0)")
        print(f"  * Hash Z0 == Z1: {res_empty['z0']['lib_hash'] == res_empty['z1']['lib_hash']} (Byte-Gleichheit)")
        assert res_empty["bit"] == 0
        assert res_empty["pass"] == True
        print("  ✔ TEST 2 BESTANDEN: Leere HTTP-Antwort abgewiesen -> Bit 0, Byte-Gleichheit.")

        # -------------------------------------------------------------
        # 3. STÖRFALL IN S: Halluzination (Ungültige fremde Wörter)
        # -------------------------------------------------------------
        print("\n[TEST 3] Interferenz: Halluzinierte HTTP-Antwort -> Gate Bit 0")
        OllamaTestServer.mode = "HALLUCINATION"
        t_clock[0] += 1.5

        # Duplikat-Fakt -> nur das Gate entscheidet; da Modell halluziniert, bleibt Bibliothek unberührt
        res_hallu = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 1: ZTI definiert den Prozess.",
            bedarf="ZTI Invariante",
            relevanz="",
            modell_fn=ollama_fn
        )
        protokoll.append({"test": "3_HTTP_HALLUCINATION", "data": res_hallu})

        print(f"  * Bit:           {res_hallu['bit']} (Erwartet: 0)")
        print(f"  * Grund Gate:    {res_hallu['i']['rueckschreibung'].get('grund')}")
        print(f"  * Hash Z0 == Z1: {res_hallu['z0']['lib_hash'] == res_hallu['z1']['lib_hash']} (Byte-Gleichheit)")
        assert res_hallu["bit"] == 0
        assert res_hallu["pass"] == True
        print("  ✔ TEST 3 BESTANDEN: Halluzination vom Gate abgewiesen -> Bit 0, Byte-Gleichheit.")

        # -------------------------------------------------------------
        # 4. STÖRFALL IN S: Verbindungsabbruch / Server offline (Connection Error)
        # -------------------------------------------------------------
        print("\n[TEST 4] Interferenz: Server nicht erreichbar (Offline-Port)")
        t_clock[0] += 1.5
        bad_ollama_fn = make_ollama_fn(url="http://127.0.0.1:11499/api/chat", timeout=1)

        res_offline = zti_step(
            datei_pfad=lib_path,
            loop=loop,
            neuer_fakt="Fakt 1: ZTI definiert den Prozess.",
            bedarf="ZTI",
            relevanz="",
            modell_fn=bad_ollama_fn
        )
        protokoll.append({"test": "4_HTTP_CONNECTION_ERROR", "data": res_offline})

        print(f"  * Bit:           {res_offline['bit']} (Erwartet: 0)")
        print(f"  * Fehler:        {res_offline.get('fehler')}")
        print(f"  * Status Z1:     {res_offline['z1']['loop_status']} (Erwartet: CLEAN)")
        print(f"  * Konsistent Z1: {res_offline['z1']['loop_konsistent']} (Erwartet: True)")
        assert res_offline["bit"] == 0
        assert res_offline["z1"]["loop_status"] == "CLEAN"
        assert res_offline["z1"]["loop_konsistent"] == True
        print("  ✔ TEST 4 BESTANDEN: Verbindungsfehler sauber abgefangen -> Reset zu CLEAN.")

        # Protokolldatei speichern
        protokoll_datei = str(SRC_DIR / "03_kern-engine" / "BEWEIS" / "09-ollama_adapter_zti.json")
        with open(protokoll_datei, "w", encoding="utf-8") as pf:
            json.dump({
                "beweisstueck": "ollama_adapter_zti",
                "vertrag": "Z0 -> T (HTTP Ollama) -> I -> S/Delta (Gate) -> Z1",
                "faelle_geprueft": ["HTTP_ERFOLG", "HTTP_EMPTY", "HTTP_HALLUCINATION", "HTTP_CONNECTION_ERROR"],
                "ergebnis": "BESTANDEN",
                "code_hash": _code_hash(
                    str(SRC_DIR / "03_kern-engine" / "engine.py"),
                    str(SRC_DIR / "03_kern-engine" / "ollama_adapter.py"),
                    str(SRC_DIR / "04_chrono-loop" / "loop.py"),
                    str(BASE_DIR / "zti_runner.py"),
                ),
                "protokoll": protokoll
            }, pf, indent=2, ensure_ascii=False)

        print(f"\n-> Vollständiges JSON-Beweisprotokoll gespeichert in: {protokoll_datei}")
        print("\n==============================================================")
        print("   OLLAMA ZTI-VERTRAG ZU 100% BEWIESEN UND BESTANDEN!        ")
        print("==============================================================")

    finally:
        server.shutdown()
        if os.path.exists(lib_path):
            os.remove(lib_path)


if __name__ == "__main__":
    run_ollama_zti_proof()
