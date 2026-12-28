// ============================================================================
// Module: gatter_netzwerk64
// Stufe 3: FPGA-Hardwareimplementierung der 64-Gatter ZTI-Schaltung
//
// Hardware-Schnittstelle:
//   Inputs:  clk, rst_n, z_in[15:0], t_in[15:0], phi_in[5:0]
//   Outputs: z_out[15:0], phi_out[5:0], gate_bit_out, gate_mask_out[15:0]
// ============================================================================

`timescale 1ns / 1ps

module gatter_netzwerk64 (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [15:0] z_in,
    input  wire [15:0] t_in,
    input  wire [5:0]  phi_in,
    output reg  [15:0] z_out,
    output reg  [5:0]  phi_out,
    output reg         gate_bit_out,
    output reg  [15:0] gate_mask_out
);

    // Kominatorische Netzliste (Gatter-Verknüpfungen)
    wire [15:0] mask_wire;
    wire        is_t_nonzero;
    wire        is_and_neq_t;
    wire        gate_bit_wire;
    wire [15:0] z_next_wire;
    wire [5:0]  phi_next_wire;

    // Gatter 32..47 (Gate-Logik)
    assign mask_wire      = z_in ^ t_in;
    assign is_t_nonzero   = (t_in != 16'h0000);
    assign is_and_neq_t   = ((z_in & t_in) != t_in);
    assign gate_bit_wire  = is_t_nonzero & is_and_neq_t;

    // Gatter 0..15 (Zustands-Update Logik)
    assign z_next_wire    = gate_bit_wire ? (z_in + t_in) : z_in;

    // Gatter 48..63 (Phasen-Zähler Logik, Modulo 64 = 6-Bit Überlauf)
    assign phi_next_wire  = (phi_in == 6'd63) ? 6'd0 : (phi_in + 6'd1);

    // Synchrones Register-Update im Takt (RTL Sequential Transfer)
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            z_out         <= 16'h0000;
            phi_out       <= 6'd0;
            gate_bit_out  <= 1'b0;
            gate_mask_out <= 16'h0000;
        end else begin
            z_out         <= z_next_wire;
            phi_out       <= phi_next_wire;
            gate_bit_out  <= gate_bit_wire;
            gate_mask_out <= mask_wire;
        end
    end

endmodule
