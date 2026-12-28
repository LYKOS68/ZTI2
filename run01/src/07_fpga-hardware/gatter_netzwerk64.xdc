# ============================================================================
# Constraints File: gatter_netzwerk64.xdc (Xilinx / AMD Vivado Constraint Format)
# Stufe 3B Vorbereitung: Pinbelegung & Taktquelle für Xilinx Artix-7 (XC7A35T)
# Platinen-Referenz: Digilent Basys3 / Arty A7-35T
# ============================================================================

## Haupt-Taktquelle: 100 MHz Oszillator (Eingangspin W5)
set_property PACKAGE_PIN W5 [get_ports clk]
set_property IOSTANDARD LVCMOS33 [get_ports clk]
create_clock -period 10.000 -name sys_clk_pin -waveform {0.000 5.000} [get_ports clk]

## Reset-Taste: Pushbutton active-low (Eingangspin U18)
set_property PACKAGE_PIN U18 [get_ports rst_n]
set_property IOSTANDARD LVCMOS33 [get_ports rst_n]

## Eingänge: 16-Bit Z_in (Switches SW0..SW15)
set_property PACKAGE_PIN V17 [get_ports {z_in[0]}]
set_property IOSTANDARD LVCMOS33 [get_ports {z_in[0]}]
set_property PACKAGE_PIN V16 [get_ports {z_in[1]}]
set_property IOSTANDARD LVCMOS33 [get_ports {z_in[1]}]
set_property PACKAGE_PIN W16 [get_ports {z_in[2]}]
set_property IOSTANDARD LVCMOS33 [get_ports {z_in[2]}]
set_property PACKAGE_PIN W17 [get_ports {z_in[3]}]
set_property IOSTANDARD LVCMOS33 [get_ports {z_in[3]}]

## Ausgänge: 1-Bit Gate_bit (LED LD0)
set_property PACKAGE_PIN U16 [get_ports gate_bit_out]
set_property IOSTANDARD LVCMOS33 [get_ports gate_bit_out]

## Ausgänge: 6-Bit PHI_out (LEDs LD1..LD6)
set_property PACKAGE_PIN E19 [get_ports {phi_out[0]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[0]}]
set_property PACKAGE_PIN U19 [get_ports {phi_out[1]}]
set_property IOSTANDARD LVCMOS33 [get_ports {phi_out[1]}]
