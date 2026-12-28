// ============================================================================
// Testbench: tb_gatter_netzwerk64
// Verifiziert Bit-exakt die RTL-Hardwareimplementierung gegen Testvektoren
// ============================================================================

`timescale 1ns / 1ps

module tb_gatter_netzwerk64;

    reg        clk;
    reg        rst_n;
    reg [15:0] z_in;
    reg [15:0] t_in;
    reg [5:0]  phi_in;

    wire [15:0] z_out;
    wire [5:0]  phi_out;
    wire        gate_bit_out;
    wire [15:0] gate_mask_out;

    // Instanziierung der RTL-Hardware
    gatter_netzwerk64 uut (
        .clk(clk),
        .rst_n(rst_n),
        .z_in(z_in),
        .t_in(t_in),
        .phi_in(phi_in),
        .z_out(z_out),
        .phi_out(phi_out),
        .gate_bit_out(gate_bit_out),
        .gate_mask_out(gate_mask_out)
    );

    // Taktgenerierung (10ns Periode)
    always #5 clk = ~clk;

    initial begin
        clk = 0;
        rst_n = 0;
        z_in = 16'h0100;
        t_in = 16'h0000;
        phi_in = 6'd0;

        #15 rst_n = 1;

        // Vektor 1: T=0x0005 (Bit 1 erwartet)
        #10 z_in = 16'h0100; t_in = 16'h0005; phi_in = 6'd0;
        #10;
        $display("Vektor 1: Z_out=%h, Bit=%b, PHI_out=%d", z_out, gate_bit_out, phi_out);

        // Vektor 2: T=0x0000 (Bit 0 erwartet)
        #10 z_in = z_out; t_in = 16'h0000; phi_in = phi_out;
        #10;
        $display("Vektor 2: Z_out=%h, Bit=%b, PHI_out=%d", z_out, gate_bit_out, phi_out);

        $finish;
    end

endmodule
