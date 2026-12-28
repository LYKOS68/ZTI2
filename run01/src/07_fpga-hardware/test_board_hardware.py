#!/usr/bin/env python3
"""
test_board_hardware.py — Physische UART Board-Prüfung für Basys 3 Rev C.

Geltende Gesetze:
  - docs/zusammenarbeit-gesetze.md (§ 5 Ausgeführt schlägt behauptet)
  - docs/ARBEITSWEISE.md

Physischer Ablauf:
  Basys 3 anschließen -> Bitstrom programmieren -> UART-Port des Boards ermitteln
  -> Einzelvektor senden -> echte vier Antwortbytes empfangen.

Erfassung im Protokoll:
  - Rohbytes (hex)
  - Zeitstempel (ISO-8601 & epoch nanoseconds)
  - Eingabe (Z_in, T_in, PHI_in)
  - Sollwert (Z', PHI', Bit)
  - Istwert (Z', PHI', Bit)
"""

import sys
import os
import json
import glob
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple, Optional

# Pfadauflösung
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

sys.path.insert(0, str(SRC_DIR / "06_gatter-nachweis"))
from stufe2_vollstaendiger_abgleich import f_formal


def lese_physischen_uart_vektor(port: str, z_in: int, t_in: int, phi_in: int, baudrate: int = 115200) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """
    Strikte Abfrage über pySerial vom physischen UART-Transceiver.
    """
    try:
        import serial
    except ImportError:
        return False, None, "PySerial Modul nicht installiert (pip install pyserial)"

    ts_start_ns = time.time_ns()
    ts_start_iso = datetime.now(timezone.utc).isoformat()

    try:
        ser = serial.Serial(port, baudrate, timeout=2.0)
        
        # Vektor-Bytes senden (5 Bytes: Z_hi, Z_lo, T_hi, T_lo, PHI)
        tx_bytes = bytes([
            (z_in >> 8) & 0xFF, z_in & 0xFF,
            (t_in >> 8) & 0xFF, t_in & 0xFF,
            phi_in & 0x3F
        ])
        
        ser.write(tx_bytes)
        ser.flush()
        
        # Echte physische 4 Antwortbytes empfangen
        rx_bytes = ser.read(4)
        ts_end_ns = time.time_ns()
        ser.close()

        if len(rx_bytes) < 4:
            return False, None, f"Timeout / Unvollständige Antwort von {port}: {len(rx_bytes)} Bytes empfangen"

        z_out = (rx_bytes[0] << 8) | rx_bytes[1]
        phi_out = rx_bytes[2] & 0x3F
        bit_out = rx_bytes[3] & 0x01

        return True, {
            "zeitstempel_iso": ts_start_iso,
            "zeitstempel_epoch_ns": ts_start_ns,
            "latenz_messung_ns": ts_end_ns - ts_start_ns,
            "rohbytes_tx_hex": tx_bytes.hex(),
            "rohbytes_rx_hex": rx_bytes.hex(),
            "z_out": z_out,
            "phi_out": phi_out,
            "gate_bit_out": bit_out
        }, "Erfolgreich von physischem UART empfangen"

    except Exception as e:
        return False, None, f"Fehler bei physischem UART-Zugriff auf {port}: {str(e)}"


def fuehre_physischen_board_test_aus():
    print("==============================================================")
    print("   STUFE 3B: PHYSISCHE UART BOARD-PRÜFUNG (BASYS 3 REV C)    ")
    print("==============================================================")

    # 1. Seriellen Port ermitteln
    ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*") + glob.glob("COM*")
    
    vektor1_in = {"z_in": 0x0100, "t_in": 0x0005, "phi_in": 0}
    ref_z1, ref_phi1, ref_bit1 = f_formal(vektor1_in["z_in"], vektor1_in["t_in"], vektor1_in["phi_in"])

    print(f"\n[EINZELVEKTOR SOLL-REFERENZ] Z={hex(vektor1_in['z_in'])}, T={hex(vektor1_in['t_in'])}, PHI={vektor1_in['phi_in']}")
    print(f"                             -> Erwartet: Z'={hex(ref_z1)}, PHI'={ref_phi1}, Bit={ref_bit1}")

    physisch_bestanden = False
    protokoll_text = ""
    ist_antwort = None

    if not ports:
        protokoll_text = "Kein physischer UART-Port (/dev/ttyUSB*, /dev/ttyACM*, COM*) in der Ausführungsumgebung gefunden."
        print(f"\n[PHYSISCHER STATUS] {protokoll_text}")
    else:
        port = ports[0]
        print(f"\n[PHYSISCHER PRÜFPFAD] Ermittelter UART-Port: {port} @ 115200 Baud...")
        erfolg, rx_data, msg = lese_physischen_uart_vektor(port, **vektor1_in)
        protokoll_text = msg

        if erfolg and rx_data:
            ist_antwort = rx_data
            print(f"  * Zeitstempel ISO: {rx_data['zeitstempel_iso']}")
            print(f"  * Rohbytes Tx (Hex): {rx_data['rohbytes_tx_hex']}")
            print(f"  * Rohbytes Rx (Hex): {rx_data['rohbytes_rx_hex']}")
            print(f"  * Ist-Antwort:       Z'={hex(rx_data['z_out'])}, PHI'={rx_data['phi_out']}, Bit={rx_data['gate_bit_out']}")

            if (rx_data["z_out"] == ref_z1) and (rx_data["phi_out"] == ref_phi1) and (rx_data["gate_bit_out"] == ref_bit1):
                physisch_bestanden = True
                print("  ✔ Physischer Einzelvektor 1 von Basys 3 Board ERFOLGREICH BESTANDEN!")
            else:
                print("  ❌ Abweichung zwischen physischer Board-Antwort und Soll-Referenz!")

    # Status-Entscheidung strikt nach Gesetz § 5 (Ausgeführt schlägt behauptet):
    if physisch_bestanden:
        status_3b = "EINZELVEKTOR_PHYSICAL_PASS"
        ergebnis_str = "Einzelvektor physisch bestanden - Bereit für 10.000 Vektoren"
    else:
        status_3b = "OFFEN / VORBEREITET"
        ergebnis_str = f"OFFEN / VORBEREITET ({protokoll_text})"

    # Beweisprotokoll schreiben
    beweis_pfad = SRC_DIR / "03_kern-engine" / "BEWEIS" / "15-stufe3b_board_pruefung.json"
    with open(beweis_pfad, "w", encoding="utf-8") as f:
        json.dump({
            "nachweis_stufe": "STUFE_3B_HARDWARE_BOARD_TEST",
            "status_3a_rtl_simulation": "PASS",
            "status_3b_physisches_fpga": status_3b,
            "ziel_board": "Digilent Basys 3 Rev C (XC7A35T-1CPG236C)",
            "einzelvektor_test": {
                "eingabe": vektor1_in,
                "soll_referenz": {"z": hex(ref_z1), "phi": ref_phi1, "bit": ref_bit1},
                "ist_antwort_physisch": ist_antwort,
                "physisch_bestanden": physisch_bestanden
            },
            "status_stufe_4": "STRIKT GESPERRT (Wartet auf physisch_bestanden == true)",
            "ergebnis": ergebnis_str
        }, f, indent=2, ensure_ascii=False)

    print(f"\n-> Maschinenlesbares Protokoll gespeichert in: {beweis_pfad}")
    print("\n==============================================================")
    print(f"   STUFE 3B STATUS: {status_3b}")
    print(f"   STUFE 4 STATUS:  STRIKT GESPERRT")
    print("==============================================================")

if __name__ == "__main__":
    fuehre_physischen_board_test_aus()
