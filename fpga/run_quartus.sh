#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
mkdir -p reports

local_tools="$(pwd -P)/../../.tools/ubuntu-noble-amd64/usr"
verilator_cmd=(verilator)
yosys_cmd=(yosys)
if [[ -x "$local_tools/bin/verilator_bin" && -x "$local_tools/bin/yosys" ]]; then
    verilator_cmd=(env "VERILATOR_ROOT=$local_tools/share/verilator" "$local_tools/bin/verilator_bin")
    yosys_cmd=("$local_tools/bin/yosys")
fi

# 1. Open-source FPGA wrapper lint & Cyclone V ALM pre-synthesis verification (Yosys)
{
    echo "=== Verilator Lint: fpga_top + src/maf_io.sv ==="
    "${verilator_cmd[@]}" --version
    "${verilator_cmd[@]}" --lint-only -Wall --top-module fpga_top ../src/maf_io.sv fpga_top.sv
    echo "PASS: Verilator lint (fpga_top)"
    echo ""
    echo "=== Yosys Cyclone V Pre-Synthesis Verification (begin:map_ffs + generic -noabc; NOT Quartus Fitter/STA) ==="
    echo "Note: Local .tools Yosys bundle omits yosys-abc, so synth_intel_alm runs through map_ffs (IO/CLKBUF/FF mapping) without ABC9 LUT packing."
    "${yosys_cmd[@]}" -V
    "${yosys_cmd[@]}" -Q -T -p "read_verilog -sv ../src/maf_io.sv fpga_top.sv; synth_intel_alm -family cyclonev -top fpga_top -run begin:map_ffs; check; stat"
    echo ""
    echo "=== Yosys Generic Synthesis Check (fpga_top, -noabc) ==="
    "${yosys_cmd[@]}" -Q -T -p "read_verilog -sv ../src/maf_io.sv fpga_top.sv; synth -top fpga_top -noabc; check -assert; stat"
} 2>&1 | tee reports/yosys_cyclonev_precheck.log

# 2. Attempt Intel/Altera Quartus Prime compilation if installed
quartus_bin=""
if command -v quartus_sh >/dev/null 2>&1; then
    quartus_bin="$(command -v quartus_sh)"
else
    for candidate in \
        /opt/intelFPGA*/*/quartus/bin/quartus_sh \
        /opt/altera*/*/quartus/bin/quartus_sh \
        "$HOME"/intelFPGA*/*/quartus/bin/quartus_sh \
        "$HOME"/altera*/*/quartus/bin/quartus_sh \
        /mnt/c/intelFPGA*/*/quartus/bin64/quartus_sh.exe \
        /mnt/c/altera*/*/quartus/bin64/quartus_sh.exe; do
        if [[ -x "$candidate" ]]; then
            quartus_bin="$candidate"
            break
        fi
    done
fi

if [[ -n "$quartus_bin" ]]; then
    {
        echo "Quartus executable found: $quartus_bin"
        "$quartus_bin" --version
        "$quartus_bin" --flow compile maf_io_fpga
    } 2>&1 | tee reports/quartus_compile_attempt.log
    cp -f output_files/maf_io_fpga.fit.summary output_files/maf_io_fpga.fit.rpt \
          output_files/maf_io_fpga.sta.summary output_files/maf_io_fpga.sta.rpt \
          output_files/maf_io_fpga.flow.rpt reports/ 2>/dev/null || true
else
    {
        echo "STATUS: QUARTUS_NOT_INSTALLED"
        echo "Timestamp: $(date -Iseconds)"
        echo "Checked PATH and standard WSL/Linux/Windows directories:"
        echo "  - PATH (quartus_sh)"
        echo "  - /opt/intelFPGA*/*/quartus/bin/quartus_sh"
        echo "  - /opt/altera*/*/quartus/bin/quartus_sh"
        echo "  - $HOME/intelFPGA*/*/quartus/bin/quartus_sh"
        echo "  - /mnt/c/intelFPGA*/*/quartus/bin64/quartus_sh.exe"
        echo "  - /mnt/c/altera*/*/quartus/bin64/quartus_sh.exe"
        if [[ -d /mnt/c/altera/25.1std ]]; then
            echo "Detected directory /mnt/c/altera/25.1std containing:"
            ls -1 /mnt/c/altera/25.1std
            echo "Note: Only Questa - Altera FPGA Starter Edition 25.1std (questa_fse) is installed; Quartus Prime compiler is absent."
        fi
        echo "Action required: Open maf_io_fpga.qpf in Quartus Prime Lite or run 'quartus_sh --flow compile maf_io_fpga' on a system with Quartus Prime + Cyclone V device support installed."
        echo "No Quartus ALM, Fitter, or TimeQuest Fmax numbers were fabricated."
    } 2>&1 | tee reports/quartus_compile_attempt.log
fi
