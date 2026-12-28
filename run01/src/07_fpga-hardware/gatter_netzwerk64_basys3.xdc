# ============================================================================
# Official Master Constraint File: gatter_netzwerk64_basys3.xdc
# Ziel-Board: Exklusiv Digilent Basys 3 (Artix-7 XC7A35T-1CPG236C)
# Quelle: Offizielles Digilent Basys 3 Master XDC (Reference Manual)
# ============================================================================

## Haupt-Taktquelle: 100 MHz Oszillator (Eingangspin W5)
set_property PACKAGE_PIN W5 [get_ports clk]
set_property IOSTANDARD LVCMOS33 [get_ports clk]
create_clock -period 10.000 -name sys_clk_pin -waveform {0.000 5.000} [get_ports clk]

## Reset-Taste: Pushbutton Center btnC (Eingangspin U18)
set_property PACKAGE_PIN U18 [get_ports rst_n]
set_property IOSTANDARD LVCMOS33 [get_ports rst_n]

## USB-UART Interface (Serieller Prüfpfad zum Host-Computer)
## UART Rx: USB-UART Transceiver Pin B18
set_property PACKAGE_PIN B18 [get_ports uart_rx]
set_property IOSTANDARD LVCMOS33 [get_ports uart_rx]

## UART Tx: USB-UART Transceiver Pin A18
set_property PACKAGE_PIN A18 [get_ports uart_tx]
set_property IOSTANDARD LVCMOS33 [get_ports uart_tx]

## Hardware Status LEDs (Basys 3 Onboard LEDs)
set_property PACKAGE_PIN U16 [get_ports gate_bit_out]
set_property IOSTANDARD LVCMOS33 [get_ports gate_bit_out]

set_property PACKAGE_PIN E19 [get_ports {phi_out[0]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[0]}]
set_property PACKAGE_PIN U19 [get_ports {phi_out[1]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[1]}]
set_property PACKAGE_PIN V19 [get_ports {phi_out[2]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[2]}]
set_property PACKAGE_PIN W18 [get_ports {phi_out[3]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[3]}]
set_property PACKAGE_PIN U15 [get_ports {phi_out[4]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[4]}]
set_property PACKAGE_PIN U14 [get_ports {phi_out[5]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[5]}]
