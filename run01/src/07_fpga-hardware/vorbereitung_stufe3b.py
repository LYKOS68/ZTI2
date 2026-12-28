#!/usr/bin/env python3
"""
vorbereitung_stufe3b.py — Vorbereitung Stufe 3B gemäß Arbeitsweise (§ 2·0) & Entwicklungsphilosophie.

Betriebsvertrag:
  - Ziel: Physischer Hardware-Nachweis auf FPGA (Synthese, Bitstream, Pinbelegung, Reale Ausführung).
  - Verbot von Hochrechnungen: Keine Schätzwerte als Messdaten.
  - Stufenstatus: STUFE_3A = PASS, STUFE_3B = OFFEN (Vorbereitet).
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

def erstelle_vorbereitung_3b():
    print("==============================================================")
    print("   STUFE 3B VORBEREITUNG (GEMÄSS ARBEITSWEISE & PHILOSOPHIE)  ")
    print("==============================================================")

    # 8-Punkte Schritt-Definition nach § 2·0 aus ARBEITSWEISE.md
    schritt_definition = {
        "ziel": "Überführung der verifizierten RTL-Netzliste gatter_netzwerk64.v auf physische FPGA-Hardware inklusive Bitstream-Synthese und Pinbelegung.",
        "mindestkriterien": [
            "Festlegung von Ziel-FPGA, Entwicklungsboard und Synthese-Toolchain",
            "Erstellung der Constraint-Datei (XDC/UCF) mit Pinbelegung und 100MHz Taktquelle",
            "Synthese & Bitstream-Generierung aus gatter_netzwerk64.v",
            "Physischer Hardware-Test mit 10.000 Referenzvektoren auf I/O-Pins",
            "Bit-exakte Übereinstimmung (Hardwareausgabe == Referenzausgabe)"
        ],
        "qualitaetskriterien": [
            "Null Bit-Abweichungen an physischen Pins",
            "Deterministische Signalstabilität an posedge clk",
            "Keine Hochrechnungen oder Schätzwerte"
        ],
        "erlaubte_mittel": [
            "gatter_netzwerk64.v",
            "tb_gatter_netzwerk64.v",
            "gatter_netzwerk64.xdc",
            "Vivado / Yosys Toolchain",
            "Python Testbench-Orchestrierung"
        ],
        "erwartetes_ergebnis": "Durchgeführter physischer Hardware-Test mit gemessenen Signalen.",
        "pruefverfahren": "Bit-für-Bit Vergleicher zwischen Hardware-Signal und f_formal.",
        "fehlerbedingungen": "Jede Signalabweichung, fehlerhafter Reset oder abgebrochene Synthese.",
        "verbote": [
            "Keine Hochrechnungen oder Schätzungen als Messwerte verwenden",
            "Keine Änderung der geprüften Funktion während der Messung",
            "Keine Energie-, Nanosekunden- oder Wirtschaftlichkeitsbehauptungen vor Stufe 4-6"
        ]
    }

    # Hardware-Spezifikation für 3B
    hardware_spezifikation = {
        "fpga_baustein": "Xilinx Artix-7 XC7A35T-1CPG236C",
        "entwicklungsplatine": "Digilent Basys 3 / Arty A7-35T",
        "synthese_werkzeug": "Xilinx Vivado Design Suite / Yosys Open FPGA Stack",
        "taktquelle": "100.000 MHz Oszillator (10.0 ns Taktperiode) an Pin W5",
        "reset_taste": "Pushbutton active-low an Pin U18",
        "pinbelegung_datei": "src/07_fpga-hardware/gatter_netzwerk64.xdc",
        "hdl_quelle": "src/07_fpga-hardware/gatter_netzwerk64.v"
    }

    # Protokoll-Datei für 3B Vorbereitung schreiben
    beweis_pfad = SRC_DIR / "03_kern-engine" / "BEWEIS" / "14-stufe3b_vorbereitung.json"
    with open(beweis_pfad, "w", encoding="utf-8") as f:
        json.dump({
            "nachweis_stufe": "STUFE_3B_HARDWARE_PREPARATION",
            "status_3a_rtl_simulation": "PASS",
            "status_3b_physisches_fpga": "OFFEN (Vorbereitet & Spezifiziert)",
            "schritt_definition_2_0": schritt_definition,
            "hardware_spezifikation": hardware_spezifikation,
            "ergebnis": "VORBEREITET"
        }, f, indent=2, ensure_ascii=False)

    print(f"\n[SPEZIFIKATION] Ziel-FPGA:        {hardware_spezifikation['fpga_baustein']}")
    print(f"[SPEZIFIKATION] Platine:          {hardware_spezifikation['entwicklungsplatine']}")
    print(f"[SPEZIFIKATION] Synthese-Tool:    {hardware_spezifikation['synthese_werkzeug']}")
    print(f"[SPEZIFIKATION] Constraint-Datei: {hardware_spezifikation['pinbelegung_datei']}")
    print(f"\n-> Vorbereitungsprotokoll gespeichert in: {beweis_pfad}")
    print("\n==============================================================")
    print("   STUFE 3B ORDNUNGSGEMÄSS SPEZIFIZIERT & VORBEREITET!        ")
    print("==============================================================")

if __name__ == "__main__":
    erstelle_vorbereitung_3b()
