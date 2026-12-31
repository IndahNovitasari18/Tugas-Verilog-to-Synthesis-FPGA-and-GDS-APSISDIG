# Quartus Prime full compilation & STA flow script
# Run with: quartus_sh -t compile_quartus.tcl
package require ::quartus::flow

project_open maf_io_fpga
execute_flow -compile
project_close
