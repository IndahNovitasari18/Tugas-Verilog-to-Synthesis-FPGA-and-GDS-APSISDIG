# Same SDC saved as maf_io.sdc for consistency with plan & Naila report naming
create_clock -name CLOCK_25 -period 40.000 [get_ports {CLOCK_25}]

derive_clock_uncertainty

set_false_path -from [get_ports {KEY0_RST_N}]

set_input_delay  -clock CLOCK_25 -max 2.000 [get_ports {in_valid in_ready sample_in[*] out_en sum[*]}]
set_input_delay  -clock CLOCK_25 -min 0.000 [get_ports {in_valid in_ready sample_in[*] out_en sum[*]}]
set_output_delay -clock CLOCK_25 -max 2.000 [get_ports {pending_sample[*] out_valid sample_out[*]}]
set_output_delay -clock CLOCK_25 -min 0.000 [get_ports {pending_sample[*] out_valid sample_out[*]}]
