#!/usr/bin/env python3
"""
spezifikation_stufe3b.py — Exakte Spezifikation und Vorbereitung von STUFE 3B.

Geltende Gesetze:
  - docs/zusammenarbeit-gesetze.md (§ 4.0 Schritt-Definition, § 5 Gesetze)
  - docs/ARBEITSWEISE.md
  - docs/entwicklungsphilo.txt

Status:
  STUFE_3A = PASS (RTL-Simulationsnachweis)
  STUFE_3B = OFFEN / VORBEREITET (Synthese, Bitstream, Basys 3 Board-Pintest)
"""

import sys
import os
import json
from pathlib import Path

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

def erstelle_spezifikation_3b():
    print("==============================================================")
    print("   STUFE 3B SPEZIFIKATION & PRÜFPFAD (ZUSAMMENARBEIT-GESETZE) ")
    print("==============================================================")

    # Schritt-Definition (§ 4.0 aus zusammenarbeit-gesetze.md)
    schritt_def = {
        "ziel": "Aufbau eines automatisierten hardwarenahen Prüfpfads via UART auf exklusiv dem Digilent Basys 3 FPGA-Board zur physischen Validierung von gatter_netzwerk64.v.",
        "mindestkriterien": [
            "Exklusive Festlegung auf Digilent Basys 3 (Artix-7 XC7A35T-1CPG236C)",
            "Pins exklusiv aus offizieller Digilent Basys 3 Master XDC Datei",
            "Aufbau des seriellen Prüfpfads: Host (Z,T,Φ) -> UART -> FPGA Register -> gatter_netzwerk64 -> UART -> Host Vergleich",
            "Synthese, Implementierung & Bitstrom-Generierung über Vivado / Yosys",
            "Bit-exakter Test aller 10.000 Vektoren auf realer Board-Hardware"
        ],
        "qualitaetskriterien": [
            "0 Bit-Abweichungen an physischen Signalen",
            "Verifizierter Hardware-Reset (Button btnC / Pin U18)",
            "Stabiles Taktverhalten an 100 MHz Oszillator (Pin W5)",
            "Reproduzierbares maschinenlesbares Hardware-Messprotokoll"
        ],
        "erlaubte_mittel": [
            "src/07_fpga-hardware/gatter_netzwerk64.v",
            "src/07_fpga-hardware/fpga_uart_harness.v",
            "src/07_fpga-hardware/gatter_netzwerk64_basys3.xdc",
            "Vivado / Yosys Toolchain",
            "PySerial / UART Prüfskript"
        ],
        "erwartetes_ergebnis": "Physisches Board-Messprotokoll mit 0 Abweichungen.",
        "pruefverfahren": "Automatisierter UART-Protokollvergleich zwischen physischer FPGA-Antwort und f_formal.",
        "fehlerbedingungen": "Jede Signalabweichung, abgebrochene Synthese oder Timing-Violation.",
        "verbote": [
            "Keine Vermischung von Boards (Arty A7 und Basys 3 getrennt halten)",
            "Keine Hochrechnungen oder Schätzwerte als Messdaten",
            "Keine Änderung der geprüften Funktion während der Messung",
            "Keine Leistung-, Energie- oder Wirtschaftlichkeitsbehauptungen vor Stufe 4-6"
        ]
    }

    # Exklusive Board-Spezifikation (Digilent Basys 3)
    board_spezifikation = {
        "ziel_board_exklusiv": "Digilent Basys 3 (Artix-7 XC7A35T-1CPG236C)",
        "taktquelle_pin": "W5 (100.000 MHz Oszillator)",
        "reset_pin": "U18 (Pushbutton Center btnC)",
        "uart_rx_pin": "B18 (USB-UART Rx)",
        "uart_tx_pin": "A18 (USB-UART Tx)",
        "baudrate": 115200,
        "constraint_datei": "src/07_fpga-hardware/gatter_netzwerk64_basys3.xdc",
        "harness_datei": "src/07_fpga-hardware/fpga_uart_harness.v"
    }

    # Protokoll-Datei für Stufe 3B speichern
    beweis_pfad = SRC_DIR / "03_kern-engine" / "BEWEIS" / "14-stufe3b_spezifikation.json"
    with open(beweis_pfad, "w", encoding="utf-8") as f:
        json.dump({
            "nachweis_stufe": "STUFE_3B_HARDWARE_TESTPATH_SPECIFIED",
            "status_3a_rtl_simulation": "PASS",
            "status_3b_physisches_fpga": "OFFEN / VORBEREITET (Gesperrt bis physischer Boardnachweis erbracht)",
            "schritt_definition_gesetze_4_0": schritt_def,
            "board_spezifikation": board_spezifikation,
            "abschluss_kriterien_fuer_pass": [
                "0 Bit-Abweichungen",
                "Reset-Verhalten auf Board bestanden",
                "Taktverhalten bestanden",
                "Reproduzierbares Messprotokoll vorhanden"
            ],
            "ergebnis": "OFFEN / VORBEREITET"
        }, f, indent=2, ensure_ascii=False)

    print(f"\n[BOARD-FESTLEGUNG] Zielboard:      {board_spezifikation['ziel_board_exklusiv']}")
    print(f"[PRÜFPFAD] UART Rx/Tx Pins:        Pin B18 (Rx) / Pin A18 (Tx) @ 115200 Baud")
    print(f"[TAKT & RESET] Oszillator / Reset: Pin W5 (100MHz) / Pin U18 (btnC)")
    print(f"[STATUS] Stufe 3B Status:          OFFEN / VORBEREITET")
    print(f"\n-> Spezifikationsprotokoll gespeichert in: {beweis_pfad}")
    print("\n==============================================================")
    print("   STUFE 3B EXKLUSIV SPEZIFIZIERT - STATUS: OFFEN / VORBEREITET")
    print("==============================================================")

if __name__ == "__main__":
    erstelle_spezifikation_3b()
