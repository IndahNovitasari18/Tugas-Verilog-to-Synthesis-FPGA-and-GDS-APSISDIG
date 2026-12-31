# Individual Assignment — Synchronous Input/Output Register Interface (`maf_io`)

**Student:** Indah Novitasari Dwi Saputro  
**NIM:** `101032430028`  
**Course:** ACK3DAB3 — Aplikasi Sistem Digital  
**Original Group Project:** `../Moving_Average_Filter_READMEs/` (unmodified)  
**Scope:** Standalone extraction, self-checking verification, FPGA Quartus preparation, and SkyWater SKY130A RTL-to-GDSII hardening of the Synchronous Input/Output Register Interface (`maf_io.sv`).

---

## Directory Layout

| Path | Description |
|---|---|
| `src/maf_io.sv` | Standalone synthesizable SystemVerilog module extracting `pending_sample[7:0]`, division-by-four `sum[9:2]`, `sample_out[7:0]`, and 1-cycle `out_valid` from `moving_average_core.sv` |
| `tb/golden_model_io.py` | Python golden vector generator (all 13 moving-average scenarios) |
| `tb/test_vectors_io.txt` | Generated golden test vectors (`action sample sum expected_out label`) |
| `tb/tb_maf_io.sv` | Self-checking testbench (13 protocol scenarios + 4 unit suites including exhaustive 1,024-value div-by-4 sweep) |
| `tb/maf_io_view.gtkw` | Pre-configured GTKWave view file for one-command waveform inspection |
| `tb/plot_vcd_svg.py` | Pure-Python VCD extractor generating `docs/figures/gambar2_maf_io_waveform.svg` |
| `tb/run.sh` | Reproducible verification runner (Verilator lint, Icarus sim, VCD plot, Yosys generic synth) |
| `tb/lint.log`, `tb/simulation.log`, `tb/synthesis.log`, `tb/waveform_maf_io.vcd` | Actual verification logs and waveform dump |
| `fpga/` | Ready-to-compile Quartus Prime project (`fpga_top.sv`, `maf_io.sdc`, `maf_io_fpga.qpf`, `maf_io_fpga.qsf`, `compile_quartus.tcl`, `run_quartus.sh`) & `reports/` |
| `librelane/config.json` | Adapted LibreLane SKY130 configuration (`DESIGN_NAME = "maf_io"`, `CLOCK_PERIOD = 40.0 ns`) |
| `librelane/run_librelane.sh`, `librelane/librelane_run.log` | LibreLane v3.1.1 Docker run script and full log |
| `librelane/metrics_summary.json`, `librelane/gds/` | Final `metrics.json` and GDSII layouts (`maf_io.gds`, `maf_io.klayout.gds`) |
| `librelane/runs/RUN_2026-12-31_06-09-01/` | Full LibreLane Classic flow run artifacts (81/81 stages) |
| `Tugas Verilog to Synthesis FPGA and GDS_IndahNovitasariDwiSaputro_101032430028_TK4805.docx` & `.pdf` | Final Bahasa Indonesia project report in Microsoft Word and PDF (10 pages, A4, all 7 figures matching reference report structure) |
| `docs/ASIC_FPGA_METRICS_REPORT.md` | Complete Bahasa Indonesia engineering & metrics analysis report |
| `docs/SCREENSHOT_CAPTURE_GUIDE.md` | Step-by-step guide to capture all report figures matching Naila Az Zahra's reference report |
| `docs/figures/` | Telkom cover logo (`telkom_logo.png`), Gambar 1 (`gambar1_blok_fungsi_maf_io.png`), Gambar 2 (`gambar2_respons_vcd_maf_io.png`), Gambar 3 (`gambar3_gtkwave_waveform.png`), Gambar 4 (`gambar4_fpga_flow_summary.png`), Gambar 5 (`gambar5_fpga_timing_summary.png`), Gambar 6 (`gambar6_fpga_rtl_viewer.png`), Gambar 7 (`gambar7_klayout_gds_window.png`), & LibreLane GDS render (`maf_io_gds_render.png`) |
| `Makefile` | Convenience commands (`make lint`, `make sim`, `make synth`, `make wave`, `make fpga`, `make asic`) |

---

## Summary of Actual Results

1. **RTL Lint (`Verilator 5.020`):** `PASS: Verilator lint` (`0` errors, `0` warnings) on both `src/maf_io.sv` and `fpga/fpga_top.sv`.
2. **Functional Simulation (`Icarus Verilog 12.0`):** `checks=9421; errors=0; RESULT: PASS` (`13` protocol scenarios = `597` outputs, `1,740` busy cycles, `3` mid-transaction resets + `4` unit suites including exhaustive `0..1023` division-by-four check).
3. **Generic Synthesis (`Yosys 0.33`):** `18` generic cells (`1 $_AND_`, `16 $_SDFFE_PN0P_`, `1 $_SDFF_PN0_`, `17` FFs), `0` problems (`check -assert`).
4. **FPGA Quartus Synthesis & STA (`Cyclone V 5CGXFC7D6F27C6`):**
   - **Prepared:** `fpga_top.sv`, `maf_io.sdc` (25 MHz / 40.0 ns), `maf_io_fpga.qpf`, `maf_io_fpga.qsf`, `compile_quartus.tcl`, `run_quartus.sh`.
   - **Pre-check passed:** Verilator lint clean + Yosys `synth_intel_alm -family cyclonev -run begin:map_ffs` (`40` I/O buffers, `19` FFs, `0` problems).
   - **Honest status — Not executed locally:** Intel/Altera Quartus Prime compiler (`quartus_sh`) is **not installed** on WSL2 or Windows (`C:\altera\25.1std` contains only `Questa - Altera FPGA Starter Edition 25.1std` in `questa_fse/`). No Quartus ALM or Fmax values were fabricated. See `fpga/reports/FPGA_IMPLEMENTATION_STATUS.md`.
5. **ASIC RTL-to-GDSII (`LibreLane v3.1.1`, `sky130A` / `sky130_fd_sc_hd`, `RUN_2026-12-31_06-09-01`):**
   - **Status:** Complete (`81/81` stages passed).
   - **Synthesis / Area:** `71` synthesized cells (`790.76 µm²`, `17` FFs); `239` post-PNR standard cells (`1,283.73 µm²`); die `110.0 × 110.0 µm` (`12,100 µm²`); core `8,608.26 µm²`; utilization `14.91%`.
   - **Timing (40.0 ns / 25 MHz target):** Setup WS `+30.065 ns` (`max_ss_100C_1v60`) / `+30.849 ns` (`nom_tt_025C_1v80`); Hold WS `+0.117 ns` (`min_ff_n40C_1v95`) / `+0.341 ns` (`nom_tt_025C_1v80`); WNS/TNS = `0 / 0`; OpenSTA Fmax = `370.79 MHz` (worst corner) / `682.70 MHz` (`nom_tt_025C_1v80`).
   - **Power (`nom_tt_025C_1v80`):** `47.00 µW` (`35.065 µW` internal, `11.932 µW` switching, `2.584 nW` leakage).
   - **Signoff:** Magic DRC `0`, KLayout DRC `0`, Routing DRC `0`, Netgen LVS `0`, KLayout XOR `0`, Antenna `0`, wirelength `2,305 µm`, worst IR drop `0.014 mV`.

---

## Reproduction Commands

Run from `Indah_Assignment/`:

```bash
make lint    # Verilator 5.020 lint -> tb/lint.log
make sim     # Golden vectors + Icarus simulation -> tb/simulation.log, tb/waveform_maf_io.vcd, SVG plot
make synth   # Yosys generic synthesis -> tb/synthesis.log
make wave    # Open waveform in GTKWave with tb/maf_io_view.gtkw
make fpga    # Run FPGA wrapper lint, Yosys Cyclone V pre-check, and Quartus compile if installed
make asic    # Run LibreLane v3.1.1 Dockerized SKY130A RTL-to-GDSII flow
```
