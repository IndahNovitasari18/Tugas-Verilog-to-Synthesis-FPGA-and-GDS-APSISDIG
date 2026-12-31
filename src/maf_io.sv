`timescale 1ns/1ps

// =============================================================================
// Module      : maf_io
// Project     : Moving Average Filter — Individual Assignment
// Student     : Indah Novitasari Dwi Saputro (101032430028)
// Focus       : Synchronous Input/Output Register Interface
// Description : Standalone extraction of the input sample register
//               (pending_sample), combinational division-by-four truncation
//               (sum[9:2]), registered output sample (sample_out), and
//               single-cycle output-valid logic (out_valid) from
//               moving_average_core.sv. Preserves original widths,
//               synchronous active-low reset, hold semantics, and timing.
// =============================================================================
module maf_io (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       in_valid,
    input  logic       in_ready,
    input  logic [7:0] sample_in,
    output logic [7:0] pending_sample,
    input  logic       out_en,
    input  logic [9:0] sum,
    output logic       out_valid,
    output logic [7:0] sample_out
);
    logic [7:0] div4_sample;

    // Intentionally discarded fractional bits for floor(sum / 4) truncation.
    wire _unused_sum_lsbs = &{1'b0, sum[1:0], 1'b0};

    // Combinational division-by-four logic:
    // At most 4 * 255 = 1020 fits in 10 bits. Discarding two LSBs divides by four.
    assign div4_sample = sum[9:2];

    // Synchronous input sample register, output register, and one-cycle out_valid logic.
    always_ff @(posedge clk) begin
        if (!rst_n) begin
            pending_sample <= '0;
            out_valid      <= 1'b0;
            sample_out     <= '0;
        end else begin
            out_valid <= 1'b0;

            if (in_ready && in_valid) begin
                pending_sample <= sample_in;
            end

            if (out_en) begin
                sample_out <= div4_sample;
                out_valid  <= 1'b1;
            end
        end
    end
endmodule
