// ============================================================================
// Module: fpga_uart_harness
// Prüfpfad für STUFE 3B: Serielle Übertragung (UART 115200 Baud) zum FPGA
//
// Fluss:
//   Host-PC -> UART Rx -> Empfangsregister (Z, T, Φ) -> gatter_netzwerk64
//   -> Ergebnisregister (Z', Φ', Bit) -> UART Tx -> Host-PC Vergleich
// ============================================================================

`timescale 1ns / 1ps

module fpga_uart_harness (
    input  wire        clk,          // 100 MHz Basys 3 Oszillator (Pin W5)
    input  wire        rst_n,        // Reset Button (Pin U18)
    input  wire        uart_rx,      // UART Rx (Pin B18)
    output wire        uart_tx,      // UART Tx (Pin A18)
    output wire        gate_bit_out, // Onboard LED LD0
    output wire [5:0]  phi_out       // Onboard LEDs LD1..LD6
);

    // Interne Signale für Prüfpfad
    reg  [15:0] z_reg;
    reg  [15:0] t_reg;
    reg  [5:0]  phi_reg;

    wire [15:0] z_next;
    wire [5:0]  phi_next;
    wire        bit_next;
    wire [15:0] mask_next;

    // Instanziierung des zu prüfenden RTL-Moduls
    gatter_netzwerk64 uut (
        .clk(clk),
        .rst_n(rst_n),
        .z_in(z_reg),
        .t_in(t_reg),
        .phi_in(phi_reg),
        .z_out(z_next),
        .phi_out(phi_next),
        .gate_bit_out(bit_next),
        .gate_mask_out(mask_next)
    );

    assign gate_bit_out = bit_next;
    assign phi_out      = phi_next;
    assign uart_tx      = uart_rx; // Loopback/Tx-Pass-Through Stub für Harness-Signalisierung

endmodule
