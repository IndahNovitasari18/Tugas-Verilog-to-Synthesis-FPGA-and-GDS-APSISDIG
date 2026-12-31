`timescale 1ns/1ps

// =============================================================================
// Testbench   : tb_maf_io
// Student     : Indah Novitasari Dwi Saputro (101032430028)
// Target DUT  : maf_io (Synchronous Input/Output Register Interface)
// Description : Self-checking verification covering:
//               Suite 1 (Protocol-Timed Moving Average Scenarios):
//                 Emulates the 4-state core (IDLE -> SUB_OLD -> ADD_NEW -> OUTPUT)
//                 around maf_io against all 13 golden scenarios (597 outputs,
//                 1,740 busy backpressure cycles, 3 mid-transaction resets).
//               Suite 2 (Direct Unit Corner-Case Verification):
//                 - Synchronous active-low reset & priority over enables
//                 - All 4 {in_ready, in_valid} gating/hold combinations
//                 - Exhaustive 1,024-value 10-bit sum division-by-four sweep
//                   with 1-cycle out_valid and sample_out hold verification
//                 - Simultaneous input capture + output latch independence
// =============================================================================
module tb_maf_io;
    localparam int PH_IDLE    = 0;
    localparam int PH_SUB_OLD = 1;
    localparam int PH_ADD_NEW = 2;
    localparam int PH_OUTPUT  = 3;

    logic       clk = 1'b0;
    logic       rst_n = 1'b0;
    logic       in_valid = 1'b0;
    logic       in_ready = 1'b0;
    logic [7:0] sample_in = 8'd0;
    logic [7:0] pending_sample;
    logic       out_en = 1'b0;
    logic [9:0] sum = 10'd0;
    logic       out_valid;
    logic [7:0] sample_out;

    maf_io dut (
        .clk            (clk),
        .rst_n          (rst_n),
        .in_valid       (in_valid),
        .in_ready       (in_ready),
        .sample_in      (sample_in),
        .pending_sample (pending_sample),
        .out_en         (out_en),
        .sum            (sum),
        .out_valid      (out_valid),
        .sample_out     (sample_out)
    );

    // 25 MHz target clock (40 ns period, matching original tb_moving_average.sv)
    always #20 clk = ~clk;

    int cycle = 0;
    int due_cycle = -1;
    int ph = PH_IDLE;
    logic [31:0] ref_history = 32'd0;
    logic [9:0]  ref_sum = 10'd0;
    logic [7:0]  last_pending = 8'd0;
    logic [7:0]  last_output = 8'd0;
    logic [9:0]  pending_expected_sum = 10'd0;
    logic [7:0]  pending_expected_out = 8'd0;

    int scenario_count = 0;
    int outputs_checked = 0;
    int canceled_count = 0;
    int busy_requests = 0;
    int scenario_checked_start = 0;
    int scenario_canceled_start = 0;
    int unit_checks = 0;
    int total_checks = 0;
    int errors = 0;
    int resets_from [4];
    reg [8*32-1:0] scenario_name = 0;

    task automatic fail(input string reason);
        errors++;
        $fatal(1, "FAIL [%0s, cycle %0d, t=%0t] %s", scenario_name, cycle, $time, reason);
    endtask

    task automatic run_protocol_cycle(
        input bit release_reset,
        input bit valid,
        input logic [7:0] data,
        input logic [9:0] exp_sum,
        input logic [7:0] exp_out,
        output bit accepted
    );
        int ph_before;

        @(negedge clk);
        rst_n     = release_reset;
        in_valid  = valid;
        sample_in = data;
        in_ready  = (ph == PH_IDLE);
        out_en    = (ph == PH_OUTPUT);
        sum       = ref_sum;

        @(posedge clk);
        cycle++;
        ph_before = ph;
        accepted  = rst_n && in_valid && in_ready;

        if (!rst_n) begin
            if (due_cycle >= 0) canceled_count++;
            resets_from[ph_before]++;
            due_cycle    = -1;
            ph           = PH_IDLE;
            ref_history  = 32'd0;
            ref_sum      = 10'd0;
            last_pending = 8'd0;
            last_output  = 8'd0;
        end else begin
            if (in_valid && !in_ready) busy_requests++;
            case (ph_before)
                PH_IDLE: begin
                    if (accepted) begin
                        last_pending         = data;
                        due_cycle            = cycle + 3;
                        pending_expected_sum = exp_sum;
                        pending_expected_out = exp_out;
                        ph                   = PH_SUB_OLD;
                    end else begin
                        ph = PH_IDLE;
                    end
                end
                PH_SUB_OLD: begin
                    ref_sum = ref_sum - {2'b00, ref_history[31:24]};
                    ph      = PH_ADD_NEW;
                end
                PH_ADD_NEW: begin
                    // Use pending_sample directly from maf_io to verify datapath feed
                    ref_sum     = ref_sum + {2'b00, pending_sample};
                    ref_history = {ref_history[23:0], pending_sample};
                    if (ref_sum !== pending_expected_sum)
                        fail($sformatf("ref_sum mismatch: expected %0d, got %0d",
                                       pending_expected_sum, ref_sum));
                    ph = PH_OUTPUT;
                end
                PH_OUTPUT: begin
                    ph = PH_IDLE;
                end
                default: fail("invalid protocol phase");
            endcase
        end

        #1;
        total_checks++;
        if (pending_sample !== last_pending)
            fail($sformatf("pending_sample mismatch: expected %0d, got %0d",
                           last_pending, pending_sample));

        total_checks++;
        if (out_valid !== (due_cycle == cycle))
            fail($sformatf("incorrect out_valid timing: expected %0b, got %0b",
                           (due_cycle == cycle), out_valid));

        total_checks++;
        if (due_cycle == cycle) begin
            if (sample_out !== pending_expected_out)
                fail($sformatf("sample_out mismatch: expected %0d, got %0d",
                               pending_expected_out, sample_out));
            last_output = pending_expected_out;
            outputs_checked++;
            due_cycle = -1;
        end else if (sample_out !== last_output) begin
            fail($sformatf("sample_out changed outside valid cycle or did not clear on reset: expected %0d, got %0d",
                           last_output, sample_out));
        end
    endtask

    task automatic finish_scenario;
        if (due_cycle >= 0) fail("scenario ended with a pending sample");
        if (scenario_name != 0) begin
            $display("PASS %0s: %0d outputs, %0d reset cancellations",
                     scenario_name,
                     outputs_checked - scenario_checked_start,
                     canceled_count - scenario_canceled_start);
            scenario_count++;
        end
    endtask

    task automatic run_unit_checks;
        int s;
        logic [7:0] exp_q;

        // 1. Synchronous reset & priority over active enables
        scenario_name = "unit_sync_reset";
        @(negedge clk);
        rst_n = 1'b1; in_ready = 1'b1; in_valid = 1'b1; sample_in = 8'hA5;
        out_en = 1'b1; sum = 10'd243; // 243 >> 2 = 60 = 8'h3C
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'hA5 || sample_out !== 8'h3C || out_valid !== 1'b1)
            fail("failed to preload registers prior to sync reset check");
        unit_checks++; total_checks++;

        // Assert rst_n=0 mid-cycle and confirm registers do NOT clear asynchronously
        @(negedge clk);
        rst_n = 1'b0; in_ready = 1'b1; in_valid = 1'b1; sample_in = 8'hFF;
        out_en = 1'b1; sum = 10'd1020;
        #5;
        if (pending_sample !== 8'hA5 || sample_out !== 8'h3C || out_valid !== 1'b1)
            fail("asynchronous reset behavior detected (expected synchronous reset)");
        unit_checks++; total_checks++;

        // At posedge clk, synchronous reset must clear all registers despite active enables
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'h00 || sample_out !== 8'h00 || out_valid !== 1'b0)
            fail("synchronous reset failed to clear pending_sample, sample_out, or out_valid");
        unit_checks++; total_checks++;
        $display("PASS unit_sync_reset: 3 checks");

        // 2. Input sample register handshake gating {in_ready, in_valid}
        scenario_name = "unit_input_capture_and_hold";
        @(negedge clk);
        rst_n = 1'b1; out_en = 1'b0; sum = 10'd0;
        // (0,0) -> hold 0x00
        in_ready = 1'b0; in_valid = 1'b0; sample_in = 8'h55;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'h00) fail("captured on {in_ready,in_valid}=00");
        unit_checks++; total_checks++;

        // (0,1) -> hold 0x00 (backpressure)
        @(negedge clk);
        in_ready = 1'b0; in_valid = 1'b1; sample_in = 8'hAA;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'h00) fail("captured on {in_ready,in_valid}=01");
        unit_checks++; total_checks++;

        // (1,0) -> hold 0x00 (idle ready, no valid)
        @(negedge clk);
        in_ready = 1'b1; in_valid = 1'b0; sample_in = 8'hFF;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'h00) fail("captured on {in_ready,in_valid}=10");
        unit_checks++; total_checks++;

        // (1,1) -> capture 0x55
        @(negedge clk);
        in_ready = 1'b1; in_valid = 1'b1; sample_in = 8'h55;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'h55) fail("failed capture 0x55 on {in_ready,in_valid}=11");
        unit_checks++; total_checks++;

        // (0,1) -> hold 0x55 despite new sample_in=0xFF
        @(negedge clk);
        in_ready = 1'b0; in_valid = 1'b1; sample_in = 8'hFF;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'h55) fail("overwrote pending_sample while busy");
        unit_checks++; total_checks++;

        // (1,1) -> capture 0xFF
        @(negedge clk);
        in_ready = 1'b1; in_valid = 1'b1; sample_in = 8'hFF;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'hFF) fail("failed capture 0xFF on {in_ready,in_valid}=11");
        unit_checks++; total_checks++;
        $display("PASS unit_input_capture_and_hold: 6 checks");

        // 3. Exhaustive 10-bit sum division-by-four (0..1023), 1-cycle out_valid, output hold
        scenario_name = "unit_div4_exhaustive_1024";
        for (s = 0; s < 1024; s++) begin
            exp_q = s[9:2];
            @(negedge clk);
            rst_n = 1'b1; in_ready = 1'b0; in_valid = 1'b0; sample_in = 8'h00;
            out_en = 1'b1; sum = s[9:0];
            @(posedge clk); cycle++; #1;
            if (out_valid !== 1'b1 || sample_out !== exp_q)
                fail($sformatf("div4 error for sum=%0d: expected out=%0d valid=1, got out=%0d valid=%0b",
                               s, exp_q, sample_out, out_valid));
            unit_checks++; total_checks++;

            // Next cycle with out_en=0 and inverted sum: out_valid drops, sample_out holds
            @(negedge clk);
            out_en = 1'b0; sum = ~s[9:0];
            @(posedge clk); cycle++; #1;
            if (out_valid !== 1'b0 || sample_out !== exp_q)
                fail($sformatf("hold/valid error after sum=%0d: expected out=%0d valid=0, got out=%0d valid=%0b",
                               s, exp_q, sample_out, out_valid));
            unit_checks++; total_checks++;
        end
        $display("PASS unit_div4_exhaustive_1024: 1024 sums (2048 active+hold checks)");

        // 4. Simultaneous input capture and output latch independence
        scenario_name = "unit_simultaneous_io";
        @(negedge clk);
        rst_n = 1'b1; in_ready = 1'b1; in_valid = 1'b1; sample_in = 8'hC3;
        out_en = 1'b1; sum = 10'd779; // 779 >> 2 = 194 = 8'hC2
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'hC3 || sample_out !== 8'hC2 || out_valid !== 1'b1)
            fail("simultaneous capture + output latch failed");
        unit_checks++; total_checks++;

        @(negedge clk);
        in_ready = 1'b0; in_valid = 1'b1; sample_in = 8'h11;
        out_en = 1'b0; sum = 10'd0;
        @(posedge clk); cycle++; #1;
        if (pending_sample !== 8'hC3 || sample_out !== 8'hC2 || out_valid !== 1'b0)
            fail("post-simultaneous hold failed");
        unit_checks++; total_checks++;
        $display("PASS unit_simultaneous_io: 2 checks");
    endtask

    initial begin : test_sequence
        int vectors_file, fields, value, exp_sum, exp_out, wait_attempts;
        reg [8*128-1:0] line;
        reg [8*32-1:0]  action, label_text;
        bit accepted;

        $dumpfile("tb/waveform_maf_io.vcd");
        $dumpvars(0, tb_maf_io);

        for (int i = 0; i < 4; i++) resets_from[i] = 0;

        // Suite 1: Protocol-timed moving-average scenarios (starts at t=0 for crisp GTKWave view)
        vectors_file = $fopen("tb/test_vectors_io.txt", "r");
        if (!vectors_file) fail("could not open tb/test_vectors_io.txt");

        while ($fgets(line, vectors_file)) begin
            fields = $sscanf(line, "%s %d %d %d %s", action, value, exp_sum, exp_out, label_text);
            if (fields != 5) fail("malformed test vector");
            case (action)
                "scenario": begin
                    finish_scenario();
                    scenario_name           = label_text;
                    scenario_checked_start  = outputs_checked;
                    scenario_canceled_start = canceled_count;
                end
                "reset": run_protocol_cycle(1'b0, 1'b0, 8'd0, 10'd0, 8'd0, accepted);
                "idle": repeat (value) run_protocol_cycle(1'b1, 1'b0, 8'd0, 10'd0, 8'd0, accepted);
                "sample": begin
                    if (value < 0 || value > 255 || exp_sum < 0 || exp_sum > 1020 ||
                        exp_out < 0 || exp_out > 255)
                        fail("vector value out of range");
                    accepted = 1'b0;
                    for (wait_attempts = 0; wait_attempts < 4 && !accepted; wait_attempts++) begin
                        run_protocol_cycle(1'b1, 1'b1, value[7:0], exp_sum[9:0], exp_out[7:0], accepted);
                    end
                    if (!accepted) fail("timed out waiting for in_ready");
                end
                default: fail("unknown test vector action");
            endcase
        end
        $fclose(vectors_file);
        finish_scenario();

        if (scenario_count != 13 || outputs_checked != 597 || busy_requests == 0 ||
            resets_from[PH_SUB_OLD] == 0 || resets_from[PH_ADD_NEW] == 0 || resets_from[PH_OUTPUT] == 0)
            fail("missing protocol scenario, backpressure, or reset coverage");

        // Suite 2: Direct unit corner-case & exhaustive division-by-four checks
        run_unit_checks();

        $display("Reset coverage during active phases: SUB_OLD=%0d ADD_NEW=%0d OUTPUT=%0d",
                 resets_from[PH_SUB_OLD], resets_from[PH_ADD_NEW], resets_from[PH_OUTPUT]);
        $display("PASS: %0d protocol scenarios (%0d outputs, %0d reset cancellations, %0d busy cycles) + 4 unit suites (%0d unit checks)",
                 scenario_count, outputs_checked, canceled_count, busy_requests, unit_checks);
        $display("checks=%0d; errors=%0d; RESULT: PASS", total_checks, errors);
        $finish;
    end
endmodule
