# ============================================================================
# Vivado Synthesis & Implementation Script for Digilent Basys 3 (Artix-7 XC7A35T)
# Target Board: Digilent Basys 3 Rev C (xc7a35tcpg236-1)
# ============================================================================

# 1. Projekt & Device Setup
set project_dir "./vivado_proj"
set dev "xc7a35tcpg236-1"

create_project -force gatter_netzwerk64 $project_dir -part $dev

# 2. Quellen hinzufügen
add_files {
    ./gatter_netzwerk64.v
    ./fpga_uart_harness.v
}

# 3. Constraints hinzufügen
add_files -fileset constrs_1 ./gatter_netzwerk64_basys3.xdc

# 4. Top-Level festlegen
set_property top fpga_uart_harness [current_fileset]

# 5. Synthese ausführen
launch_runs synth_1 -jobs 4
wait_on_run synth_1

# 6. Implementierung (Place & Route) ausführen
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1

# 7. Timing & Report Auswertung
open_run impl_1
report_timing_summary -file ./timing_summary.rpt
report_utilization -file ./utilization.rpt
