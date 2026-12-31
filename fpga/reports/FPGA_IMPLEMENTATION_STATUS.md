# FPGA Implementation & Quartus Synthesis Status — `maf_io`

**Student:** Indah Novitasari Dwi Saputro (101032430028)  
**Target Module:** `maf_io` (`../src/maf_io.sv`) wrapped by `fpga_top` (`fpga_top.sv`)  
**Prepared Target Device:** Intel/Altera Cyclone V `5CGXFC7D6F27C6` (matching reference report setup)  
**Target Clock Constraint:** `CLOCK_25` = 25.0 MHz (`period = 40.000 ns`, matching ASIC `CLOCK_PERIOD = 40.0 ns`)

---

## 1. Honest Execution Status

| Stage | Status | Details / Evidence |
|---|---|---|
| Quartus project & constraint files (`maf_io_fpga.qpf`, `maf_io_fpga.qsf`, `maf_io.sdc`, `fpga_top.sv`, `compile_quartus.tcl`) | **Prepared** | All files ready for Quartus Prime Lite (Cyclone V `5CGXFC7D6F27C6`); unmodified `../src/maf_io.sv` instantiated as `u_core`. |
| Verilator 5.020 lint on `fpga_top + maf_io` | **PASS** | 0 warnings, 0 errors (`reports/yosys_cyclonev_precheck.log`). |
| Yosys 0.72 + ABC9 full Cyclone V ALM synthesis (`synth_intel_alm -family cyclonev -top fpga_top`) | **PASS** | 0 problems (`reports/yosys072_cyclonev_alm_synth.log`): `2` ALUTs (`1 MISTRAL_ALUT2`, `1 MISTRAL_ALUT3`) + `1 MISTRAL_NOT`, `19 MISTRAL_FF`, `1 MISTRAL_CLKBUF`, `23 MISTRAL_IB`, `17 MISTRAL_OB`, `0` BRAM/DSP/PLL. Synthesized hierarchical RTL schematic exported to `reports/fpga_top_rtl.dot` and `docs/figures/gambar6_fpga_rtl_viewer.png`. *Open-source Cyclone V synthesis, NOT Quartus Fitter or TimeQuest STA.* |
| Yosys 0.33 local pre-check (`synth_intel_alm -run begin:map_ffs` & `synth -noabc`) | **PASS** | 0 problems (`reports/yosys_cyclonev_precheck.log`). |
| Quartus Prime Analysis & Synthesis (`quartus_map`) | **Not Executed (Missing Tool)** | `quartus_sh` / Quartus Prime compiler is **not installed** on WSL2 or Windows (`reports/quartus_compile_attempt.log`). |
| Quartus Prime Fitter (`quartus_fit`, ALM placement, `.fit.rpt`) | **Not Executed (Missing Tool)** | Requires Intel/Altera Quartus Prime Lite + Cyclone V device support. No ALM placement counts were fabricated. |
| Quartus TimeQuest Timing Analyzer (`quartus_sta`, Slow 1100mV 85C Fmax, `.sta.rpt`) | **Not Executed (Missing Tool)** | Requires Quartus Prime compiler. No Fmax or FPGA slack numbers were fabricated. |
| Bitstream generation (`quartus_asm`, `.sof`) & live board test | **Not Executed (Missing Tool / Board)** | Requires Quartus Prime compiler and physical FPGA board. |

### Missing Dependency Verification
Inspection of the workstation verified that `/mnt/c/altera/25.1std` contains only:
- `questa_fse` (`Questa - Altera FPGA Starter Edition 25.1std.0.1129`, verified via `C:\altera\25.1std\logs\questa_fse-25.1std.0.1129-windows-install.log`)
- `logs`, `uninstall`

No `quartus/` installation directory (`quartus_sh`, `quartus_map`, `quartus_fit`, `quartus_sta`) exists on WSL2 Linux or Windows (`C:\`, `E:\`).

---

## 2. Actual Open-Source Pre-Synthesis Verification Results (Yosys 0.33)

From `reports/yosys_cyclonev_precheck.log` (clearly separated from Quartus Fitter/STA):

| Metric (Yosys 0.33 Pre-Check) | `maf_io` Core Only | `fpga_top` Wrapper + `maf_io` |
|---|---:|---:|
| Generic cells (`synth -noabc`) | 18 (`1 $_AND_`, `16 $_SDFFE_PN0P_`, `1 $_SDFF_PN0_`) | 20 (`1 $_AND_`, `2 $_DFF_PN0_`, `16 $_SDFFE_PN0P_`, `1 $_SDFF_PN0_`) |
| Flip-flops (registers) | 17 (`8` pending_sample + `8` sample_out + `1` out_valid) | 19 (`17` core + `2` `rst_sync` synchronizer FFs) |
| Cyclone V I/O buffers (`synth_intel_alm -run begin:map_ffs`) | — | 40 (`23 MISTRAL_IB` + `17 MISTRAL_OB`) |
| Block RAM / DSP / PLL | 0 / 0 / 0 | 0 / 0 / 0 |
| `check -assert` problems | 0 | 0 |

*(Note: The bundled `.tools/ubuntu-noble-amd64` Yosys package omits `yosys-abc`, so `synth_intel_alm` was run cleanly up to `map_ffs` without ABC9 LUT packing.)*

---

## 3. How to Run Actual Quartus Synthesis & Timing Analysis

Once Intel/Altera Quartus Prime Lite (24.1std or 25.1std with Cyclone V device support) is installed:

1. **CLI Compilation (recommended):**
   ```bash
   cd Indah_Assignment/fpga
   bash run_quartus.sh
   ```
   Or directly with Quartus Tcl shell:
   ```bash
   cd Indah_Assignment/fpga
   quartus_sh -t compile_quartus.tcl
   ```
2. **GUI Compilation (for Flow Summary, Fmax Summary, and RTL Viewer screenshots):**
   - Open `Indah_Assignment/fpga/maf_io_fpga.qpf` in Quartus Prime Lite.
   - Run **Processing -> Start Compilation**.
   - Inspect generated reports in `Indah_Assignment/fpga/output_files/`:
     - `maf_io_fpga.fit.summary` & `maf_io_fpga.fit.rpt` (ALMs, registers, pins)
     - `maf_io_fpga.sta.summary` & `maf_io_fpga.sta.rpt` (`Slow 1100mV 85C Model Fmax Summary`)
     - **Tools -> Netlist Viewers -> RTL Viewer** (schematic of `fpga_top`, `rst_sync[1:0]`, and `maf_io:u_core`).
