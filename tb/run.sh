#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
local_tools="$(pwd -P)/../.tools/ubuntu-noble-amd64/usr"
build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT

iverilog_cmd=(iverilog)
vvp_cmd=(vvp)
verilator_cmd=(verilator)
yosys_cmd=(yosys)
if [[ -x "$local_tools/bin/iverilog" && -x "$local_tools/bin/verilator_bin" && -x "$local_tools/bin/yosys" ]]; then
    ivl_support="$local_tools/lib/x86_64-linux-gnu/ivl"
    iverilog_cmd=("$local_tools/bin/iverilog" -B "$ivl_support")
    vvp_cmd=("$local_tools/bin/vvp" -M "$ivl_support")
    verilator_cmd=(env "VERILATOR_ROOT=$local_tools/share/verilator" "$local_tools/bin/verilator_bin")
    yosys_cmd=("$local_tools/bin/yosys")
fi

core=src/maf_io.sv

{
    "${verilator_cmd[@]}" --version
    "${verilator_cmd[@]}" --lint-only -Wall "$core"
    printf 'PASS: Verilator lint\n'
} 2>&1 | tee tb/lint.log

python3 tb/golden_model_io.py
{
    "${iverilog_cmd[@]}" -g2012 -Wall -s tb_maf_io -o "$build_dir/sim.out" \
        "$core" tb/tb_maf_io.sv
    "${vvp_cmd[@]}" "$build_dir/sim.out"
} 2>&1 | tee tb/simulation.log

python3 tb/plot_vcd_svg.py

{
    "${yosys_cmd[@]}" -V
    "${yosys_cmd[@]}" -Q -T -p "read_verilog -sv $core; synth -top maf_io -noabc; check -assert; stat"
} 2>&1 | tee tb/synthesis.log
