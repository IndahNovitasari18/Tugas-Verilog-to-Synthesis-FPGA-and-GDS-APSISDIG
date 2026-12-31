# Makefile — maf_io (Indah Novitasari Dwi Saputro — 101032430028)
# Reproducible targets aligned with reference report workflow.

SHELL := /usr/bin/env bash
LOCAL_TOOLS := $(abspath ../\.tools/ubuntu-noble-amd64/usr)
IVL_SUPPORT := $(LOCAL_TOOLS)/lib/x86_64-linux-gnu/ivl
LIBRELANE   := $(abspath ../\.venv-librelane/bin/librelane)

ifeq ($(wildcard $(LOCAL_TOOLS)/bin/verilator_bin),)
  VERILATOR := verilator
  IVERILOG  := iverilog
  VVP       := vvp
  YOSYS     := yosys
  GTKWAVE   := gtkwave
else
  VERILATOR := VERILATOR_ROOT=$(LOCAL_TOOLS)/share/verilator $(LOCAL_TOOLS)/bin/verilator_bin
  IVERILOG  := $(LOCAL_TOOLS)/bin/iverilog -B $(IVL_SUPPORT)
  VVP       := $(LOCAL_TOOLS)/bin/vvp -M $(IVL_SUPPORT)
  YOSYS     := $(LOCAL_TOOLS)/bin/yosys
  GTKWAVE   := GSETTINGS_SCHEMA_DIR=$(abspath tb/.gschemas) LD_LIBRARY_PATH=$(LOCAL_TOOLS)/lib/x86_64-linux-gnu$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH} $(LOCAL_TOOLS)/bin/gtkwave
endif

.PHONY: all lint sim synth wave fpga asic

all: lint sim synth fpga

lint:
	@set -o pipefail; { \
		$(VERILATOR) --version; \
		$(VERILATOR) --lint-only -Wall src/maf_io.sv; \
		printf 'PASS: Verilator lint\n'; \
	} 2>&1 | tee tb/lint.log

sim:
	@python3 tb/golden_model_io.py
	@set -o pipefail; { \
		$(IVERILOG) -g2012 -Wall -s tb_maf_io -o /tmp/tb_maf_io.out src/maf_io.sv tb/tb_maf_io.sv; \
		$(VVP) /tmp/tb_maf_io.out; \
	} 2>&1 | tee tb/simulation.log
	@rm -f /tmp/tb_maf_io.out
	@python3 tb/plot_vcd_svg.py

synth:
	@set -o pipefail; { \
		$(YOSYS) -V; \
		$(YOSYS) -Q -T -p "read_verilog -sv src/maf_io.sv; synth -top maf_io -noabc; check -assert; stat"; \
	} 2>&1 | tee tb/synthesis.log

wave:
	$(GTKWAVE) tb/waveform_maf_io.vcd tb/maf_io_view.gtkw &

fpga:
	bash fpga/run_quartus.sh

asic:
	bash librelane/run_librelane.sh
