`timescale 1ns/1ps

// =============================================================================
// Module      : fpga_top
// Project     : Moving Average Filter — Individual Assignment (FPGA Wrapper)
// Student     : Indah Novitasari Dwi Saputro (101032430028)
// Target FPGA : Intel/Altera Cyclone V 5CGXFC7D6F27C6
// Description : Vendor/board-specific FPGA wrapper instantiating the unmodified
//               portable core maf_io (src/maf_io.sv) with a 2-FF asynchronous-
//               assert, synchronous-release reset synchronizer on CLOCK_25.
// =============================================================================
module fpga_top (
    input  logic       CLOCK_25,
    input  logic       KEY0_RST_N,
    input  logic       in_valid,
    input  logic       in_ready,
    input  logic [7:0] sample_in,
    output logic [7:0] pending_sample,
    input  logic       out_en,
    input  logic [9:0] sum,
    output logic       out_valid,
    output logic [7:0] sample_out
);
    logic [1:0] rst_sync;
    logic       sys_rst_n;

    // Two-stage reset synchronizer: async assert on KEY0_RST_N, sync release on CLOCK_25
    always_ff @(posedge CLOCK_25 or negedge KEY0_RST_N) begin
        if (!KEY0_RST_N) begin
            rst_sync <= 2'b00;
        end else begin
            rst_sync <= {rst_sync[0], 1'b1};
        end
    end

    assign sys_rst_n = rst_sync[1];

    // Unmodified portable RTL core
    maf_io u_core (
        .clk            (CLOCK_25),
        .rst_n          (sys_rst_n),
        .in_valid       (in_valid),
        .in_ready       (in_ready),
        .sample_in      (sample_in),
        .pending_sample (pending_sample),
        .out_en         (out_en),
        .sum            (sum),
        .out_valid      (out_valid),
        .sample_out     (sample_out)
    );
endmodule
