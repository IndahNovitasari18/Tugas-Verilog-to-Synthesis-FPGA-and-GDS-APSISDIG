# Laporan Teknis Implementasi & Metrik RTL-to-GDSII — `maf_io`

**Mahasiswa:** Indah Novitasari Dwi Saputro  
**NIM:** `101032430028`  
**Mata Kuliah:** ACK3DAB3 — Aplikasi Sistem Digital  
**Proyek Asal:** Moving Average Filter (`Moving_Average_Filter_READMEs/src/moving_average_core.sv`)  
**Fokus Tugas Individu:** Synchronous Input/Output Register Interface (`maf_io.sv`)

---

## 1. Ringkasan Eksekutif

Modul `maf_io` mengekstraksi antarmuka register masukan/keluaran sinkron, logika pembagian empat (`floor(sum / 4) = sum[9:2]`), dan pembangkit sinyal `out_valid` satu siklus dari desain grup `moving_average_core.sv` tanpa mengubah lebar sinyal, perilaku reset sinkron aktif-rendah, maupun pewaktuan antar-siklus aslinya.

- **Verifikasi RTL (`Verilator 5.020` & `Icarus Verilog 12.0`):** Lint bersih (`0` error, `0` warning, `0` latch); testbench self-checking `tb_maf_io.sv` lulus seluruh 13 skenario protokol (`597` keluaran, `1.740` siklus *backpressure*, `3` pembatalan reset di tengah transaksi) dan 4 suite uji unit (termasuk sapuan menyeluruh seluruh `1.024` nilai `sum[9:0]`), total **`checks=9421; errors=0; RESULT: PASS`**.
- **Implementasi ASIC (`LibreLane v3.1.1`, `SkyWater SKY130A`, `sky130_fd_sc_hd`, run `RUN_2026-12-31_06-09-01`):** Seluruh **81/81 tahap** Classic flow tuntas pada target clock **25 MHz (`40,0 ns`)**. Sintesis Yosys menghasilkan `71` sel standar (`790,76 µm²`, `17` DFF `sky130_fd_sc_hd__dfxtp_1`), hasil akhir place-and-route `239` sel standar (`1.283,73 µm²`, utilisasi `14,91%` pada *die* `110 × 110 µm` / *core* `8.608,26 µm²`). Setup worst slack **`+30,065 ns`** (`max_ss_100C_1v60`) dan **`+30,849 ns`** (`nom_tt_025C_1v80`); hold worst slack **`+0,117 ns`** (`min_ff_n40C_1v95`) dan **`+0,341 ns`** (`nom_tt_025C_1v80`); WNS/TNS **`0 / 0`**; **Magic DRC `0`**, **KLayout DRC `0`**, **Routing DRC `0`**, **Netgen LVS `0`**, **KLayout XOR `0`**, **Antenna `0`**.
- **Implementasi FPGA (`Quartus Prime`, Cyclone V `5CGXFC7D6F27C6`):** Seluruh berkas proyek (`fpga_top.sv`, `maf_io.sdc`, `maf_io_fpga.qpf`, `maf_io_fpga.qsf`, `compile_quartus.tcl`, `run_quartus.sh`) telah disiapkan dan diverifikasi prasyarat sintesisnya melalui Verilator (`PASS`) serta Yosys (`0` problem). Namun **kompilasi Quartus Prime belum dapat dijalankan secara lokal** karena compiler Quartus Prime (`quartus_sh`) tidak terpasang pada workstation ini (hanya `Questa - Altera FPGA Starter Edition 25.1std` di `C:\altera\25.1std\questa_fse`). Tidak ada angka ALM/Fitter/Fmax Quartus yang direkayasa.

---

## 2. Audit Perangkat Lunak & Dependensi

| Tool / Komponen | Status | Lokasi / Versi Aktual | Keterangan |
|---|---|---|---|
| Python 3 | **Tersedia** | `/usr/bin/python3` (3.12.3) | Menjalankan `golden_model_io.py` & `plot_vcd_svg.py` |
| Verilator | **Tersedia** | `.tools/ubuntu-noble-amd64/usr/bin/verilator_bin` (5.020) | RTL lint (`--lint-only -Wall`) |
| Icarus Verilog + VVP | **Tersedia** | `.tools/ubuntu-noble-amd64/usr/bin/{iverilog,vvp}` (12.0) | Simulasi RTL & dump VCD |
| Yosys | **Tersedia** | `.tools/ubuntu-noble-amd64/usr/bin/yosys` (0.33) | Sintesis generik (`-noabc`) & pre-check Cyclone V (`begin:map_ffs`; `yosys-abc` tidak dibundel) |
| GTKWave | **Tersedia** | `.tools/ubuntu-noble-amd64/usr/bin/gtkwave` | Viewer waveform VCD via WSLg |
| LibreLane + Ciel | **Tersedia** | `.venv-librelane/bin/{librelane,ciel}` (v3.1.1 / v3.3.0) | Alur RTL-to-GDSII dalam Docker |
| Docker Engine | **Tersedia** | `/usr/bin/docker` (29.1.3) | Menjalankan `ghcr.io/librelane/librelane:3.1.1` (container lain tidak disentuh) |
| SkyWater SKY130A PDK | **Diunduh otomatis oleh Ciel** | `~/.ciel/ciel/sky130/versions/18519922fbe66f4bb44388c662ab9bb1daa19f53/sky130A` | Pustaka `sky130_fd_sc_hd` |
| **Quartus Prime Compiler** | **TIDAK TERPASANG** | Tidak ditemukan di WSL2 maupun Windows (`C:\altera\25.1std` hanya berisi `questa_fse`) | Proyek & SDC siap pakai; `.fit.rpt`/`.sta.rpt` menunggu instalasi Quartus Prime Lite |
| **KLayout GUI (Host)** | **TIDAK TERPASANG di host** | KLayout tersedia di dalam container LibreLane untuk signoff & render PNG | Untuk screenshot GUI interaktif, pasang `klayout` di WSL2/Windows |
| Nix | **TIDAK TERPASANG** | Tidak diperlukan | Digantikan oleh runtime Docker resmi LibreLane (`--dockerized`) |

---

## 3. Arsitektur Ekstraksi `maf_io.sv`

Dari `Moving_Average_Filter_READMEs/src/moving_average_core.sv` (baris 17, 37–39, 42–43, 53–57), empat blok fungsional antarmuka sinkron diekstraksi ke `Indah_Assignment/src/maf_io.sv`:

| Port | Arah | Lebar | Sumber pada `moving_average_core.sv` | Fungsi |
|---|---|---:|---|---|
| `clk` | input | 1 | `clk` | Clock sistem tepi naik (`posedge clk`) |
| `rst_n` | input | 1 | `rst_n` | Reset sinkron aktif-rendah |
| `in_valid` | input | 1 | `in_valid` | Menandakan `sample_in` valid |
| `in_ready` | input | 1 | `state == IDLE` | Sinyal kesiapan FSM; handshake terjadi saat `in_ready && in_valid` |
| `sample_in` | input | 8 | `sample_in[7:0]` | Sampel masukan 8-bit tak bertanda |
| `pending_sample` | output | 8 | `pending_sample[7:0]` | Register sampel masukan untuk datapath `ADD_NEW` & `history` |
| `out_en` | input | 1 | `state == OUTPUT` | Enable dari FSM untuk menyimpan rata-rata dan menegaskan `out_valid` |
| `sum` | input | 10 | `sum[9:0]` | Akumulator jumlah berjalan 10-bit (`0..1020`) |
| `out_valid` | output | 1 | `out_valid` | Strobe valid keluaran selama tepat 1 siklus clock |
| `sample_out` | output | 8 | `sample_out[7:0]` | Register keluaran `floor(sum / 4) = sum[9:2]` |
| **Total** | | **40 bit** | | **17 flip-flop internal (`8 + 8 + 1`)** |

**Properti pewaktuan yang dipertahankan 100%:**
1. Reset aktif-rendah sinkron (`if (!rst_n)` pada `posedge clk`) mengosongkan `pending_sample <= 8'd0`, `sample_out <= 8'd0`, dan `out_valid <= 1'b0` dengan prioritas lebih tinggi daripada `in_ready && in_valid` maupun `out_en`.
2. `pending_sample` hanya berubah saat `in_ready && in_valid`; pada siklus sibuk (`in_ready == 0`) nilainya tertahan stabil meski `in_valid` dan `sample_in` berubah (*backpressure protection*).
3. Pembagian empat menggunakan *bit-slicing* kombinasional `div4_sample = sum[9:2]` (membuang `sum[1:0]` tanpa pembagi perangkat keras; `_unused_sum_lsbs` menjaga kebersihan Verilator `-Wall`).
4. Saat `out_en == 1`, `sample_out <= div4_sample` dan `out_valid <= 1'b1`; pada siklus berikutnya saat `out_en == 0`, `out_valid` kembali `0` sementara `sample_out` mempertahankan nilai terakhir hingga transaksi berikutnya atau reset.

---

## 4. Hasil Verifikasi Lint, Simulasi, dan Sintesis Generik

| Pemeriksaan | Tool & Berkas Bukti | Hasil Aktual |
|---|---|---|
| RTL Lint (`maf_io.sv`) | Verilator 5.020 (`tb/lint.log`) | **PASS** — 0 error, 0 warning |
| RTL Lint (`fpga_top.sv + maf_io.sv`) | Verilator 5.020 (`fpga/reports/yosys_cyclonev_precheck.log`) | **PASS** — 0 error, 0 warning |
| Simulasi Self-Checking | Icarus Verilog 12.0 (`tb/simulation.log`) | **PASS** — `checks=9421; errors=0; RESULT: PASS` (`180.501 ns`) |
| — Suite 1 (13 skenario protokol) | `tb/test_vectors_io.txt` | 13/13 PASS; `597` keluaran cocok; `1.740` siklus *backpressure*; `3` pembatalan reset (`SUB_OLD=1`, `ADD_NEW=1`, `OUTPUT=1`) |
| — Suite 2 (4 uji unit langsung) | `tb/tb_maf_io.sv` | `unit_sync_reset` (3), `unit_input_capture_and_hold` (6), `unit_div4_exhaustive_1024` (1.024 nilai `sum` × 2 = 2.048 cek), `unit_simultaneous_io` (2) |
| Waveform VCD, Plot Vektor & Screenshot GTKWave | `tb/waveform_maf_io.vcd` (780 KB), `docs/figures/gambar2_maf_io_waveform.svg`, `docs/figures/gambar3_gtkwave_waveform.png` | Tersimpan aktual; urutan `4, 8, 12, 16, 20 -> 1, 3, 6, 10, 14` terverifikasi |
| Sintesis Generik (`maf_io`) | Yosys 0.33 (`tb/synthesis.log`) | `18` sel generik (`1 $_AND_`, `16 $_SDFFE_PN0P_`, `1 $_SDFF_PN0_`), `17` FF, `0` problem (`check -assert`) |

---

## 5. Hasil Implementasi ASIC RTL-to-GDSII (LibreLane + SKY130A)

- **Konfigurasi:** `librelane/config.json` (`DESIGN_NAME = "maf_io"`, `VERILOG_FILES = "dir::../src/maf_io.sv"`, `CLOCK_PORT = "clk"`, `CLOCK_PERIOD = 40.0 ns` / 25 MHz, `FP_SIZING = "absolute"`, `DIE_AREA = [0, 0, 110, 110]`, `PDN_VPITCH = PDN_HPITCH = 30`).
- **Run ID:** `librelane/runs/RUN_2026-12-31_06-09-01` (LibreLane v3.1.1, PDK `sky130A` rev `18519922fbe66f4bb44388c662ab9bb1daa19f53`, SCL `sky130_fd_sc_hd`).

### 5.1 Statistik Sel Yosys (Pre-PNR, `06-yosys-synthesis/reports/stat.rpt`)

| Tipe Sel Standar (`sky130_fd_sc_hd`) | Jumlah | Luas (µm²) | Peran dalam `maf_io` |
|---|---:|---:|---|
| `sky130_fd_sc_hd__dfxtp_1` | 17 | 340,326 | Register: `pending_sample[7:0]` (8), `sample_out[7:0]` (8), `out_valid` (1) |
| `sky130_fd_sc_hd__o21ai_4` | 8 | 130,125 | Logika enable + reset sinkron register keluaran |
| `sky130_fd_sc_hd__mux2i_1` | 8 | 80,077 | Multiplexer pemilihan *hold vs load* pada register 8-bit |
| `sky130_fd_sc_hd__buf_4` | 8 | 60,058 | Penyangga jalur keluaran / reset |
| `sky130_fd_sc_hd__nand4_1` | 8 | 50,048 | Gating enable & reset sinkron |
| `sky130_fd_sc_hd__nor2b_1` | 8 | 50,048 | Gating enable & reset sinkron |
| `sky130_fd_sc_hd__nand2_1` | 8 | 30,029 | Gating kontrol `in_ready && in_valid` / `rst_n` |
| `sky130_fd_sc_hd__buf_12` | 1 | 20,019 | Buffer fanout sinyal kontrol/reset |
| `sky130_fd_sc_hd__buf_2` | 3 | 15,014 | Buffer sinyal kontrol |
| `sky130_fd_sc_hd__and2_4` | 1 | 8,758 | Logika AND `in_ready && in_valid` / `out_en && rst_n` |
| `sky130_fd_sc_hd__and2_1` | 1 | 6,256 | Logika AND `out_valid` sinkron |
| **Total Yosys Synthesis** | **71** | **790,758** | **Elemen sekuensial = 340,326 µm² (43,04%)** |

### 5.2 Metrik Fisik, Timing (OpenSTA Post-PNR), Daya, dan Signoff

Seluruh nilai di bawah ini diambil langsung dari `librelane/metrics_summary.json` dan `56-openroad-stapostpnr/`:

| Metrik | Nilai Aktual | Sumber / Corner |
|---|---|---|
| Sel standar pasca-PNR (non-filler) | `239` sel (`1.283,73 µm²`) — termasuk `17` FF, `42` kombinasional, `12` buffer, `45` timing repair buffer, `4` clock buffer, `119` tap cell | `final/metrics.json` |
| Total instans termasuk filler | `993` instans (`754` filler/decap; luas `8.608,26 µm²`) | `final/metrics.json` |
| Dimensi *die* / luas *die* | `110,0 × 110,0 µm` (`12.100,0 µm²`) | `final/metrics.json` |
| Dimensi *core* / luas *core* | `98,90 × 87,04 µm` (`8.608,26 µm²`) | `final/metrics.json` |
| Utilisasi sel standar (*core*) | `14,91%` (area ditetapkan oleh kebutuhan perimeter 40 pin I/O & PDN strap, bukan kepadatan logika) | `final/metrics.json` |
| Target clock | `25,0 MHz` (`40,0 ns`) pada port `clk` | `librelane/config.json` |
| Setup Worst Slack (WS) | Worst **`+30,065 ns`** (`max_ss_100C_1v60`); nominal **`+30,849 ns`** (`nom_tt_025C_1v80`) | `56-openroad-stapostpnr/summary.rpt` |
| Hold Worst Slack (WS) | Worst **`+0,117 ns`** (`min_ff_n40C_1v95`); nominal **`+0,341 ns`** (`nom_tt_025C_1v80`) | `56-openroad-stapostpnr/summary.rpt` |
| Setup & Hold WNS / TNS | **`0 / 0`** pada seluruh 9 corner PVT | `56-openroad-stapostpnr/summary.rpt` |
| Estimasi Fmax OpenSTA (`clk`) | **`370,79 MHz`** (`max_ss_100C_1v60`, worst corner); **`682,70 MHz`** (`nom_tt_025C_1v80`); **`957,72 MHz`** (`min_ff_n40C_1v95`, best corner) | `56-openroad-stapostpnr/frequencies.rpt` |
| Jalur kritis Setup (`max_ss_100C_1v60`) | `_118_` (`dfxtp_1`) -> `output23` (`buf_2`) -> port `pending_sample[1]`, *data arrival* `1,685 ns` vs *required* `31,750 ns` (dengan output delay generik `8,0 ns` + uncertainty `0,25 ns`) | `56-openroad-stapostpnr/max_ss_100C_1v60/max.rpt` |
| Jalur kritis Hold (`min_ff_n40C_1v95`) | `_108_/Q` (`dfxtp_1`) -> `_054_` (`mux2i_1`) -> `_066_` (`nor2b_1`) -> `_077_` (`buf_4`) -> `_108_/D` (*data arrival* `0,553 ns` vs *required* `0,436 ns`, slack `+0,117 ns`) | `56-openroad-stapostpnr/min_ff_n40C_1v95/min.rpt` |
| Pelanggaran DRV (Max Slew / Cap / Fanout) | **`0 / 0 / 0`** pada seluruh 9 corner | `final/metrics.json` |
| Daya total (`nom_tt_025C_1v80`, 25 MHz) | **`47,00 µW`** (`0,0470 mW`): internal `35,065 µW` (`74,6%`), switching `11,932 µW` (`25,4%`), leakage `2,584 nW` (`0,0%`); breakdown: Clock `42,6%`, Sequential `39,0%`, Combinational `18,4%` | `56-openroad-stapostpnr/nom_tt_025C_1v80/power.rpt` |
| Daya agregat `metrics.json` (worst corner) | **`54,77 µW`** (`0,0548 mW`): internal `40,288 µW`, switching `14,477 µW`, leakage `4,156 nW` | `final/metrics.json` |
| Total panjang kawat (*wirelength*) | `2.305 µm` (rute akhir iterasi ke-3; panjang net maks `194,02 µm`) | `final/metrics.json` |
| Magic DRC / KLayout DRC / Routing DRC | **`0` / `0` / `0`** | `final/metrics.json` |
| Netgen LVS (device / net / pin) | **`0`** error (`0` unmatched device, net, maupun pin) | `final/metrics.json` |
| KLayout XOR streamout | **`0`** perbedaan | `final/metrics.json` |
| Antenna check | **`0`** net melanggar, **`0`** pin melanggar *(catatan: 2 pin input `sum[1:0]` tidak terhubung ke gate karena sengaja dibuang oleh logika div-by-4 `sum[9:2]`)* | `final/metrics.json` & `librelane_run.log` |
| Worst IR Drop (`VPWR` / `VGND`) | `0,0140 mV` (`1,40 × 10⁻⁵ V`) pada `VPWR` & `0,0138 mV` pada `VGND` *(tanpa `VSRC_LOC_FILES`)* | `final/metrics.json` |
| Keluaran GDSII | `librelane/gds/maf_io.gds` (`474 KB`), `librelane/gds/maf_io.klayout.gds` (`265 KB`), preview render `docs/figures/maf_io_gds_render.png` | `final/gds/` & `final/render/` |

---

## 6. Perbandingan FPGA vs ASIC (Berdasarkan Data Aktual)

| Aspek | FPGA Cyclone V (`5CGXFC7D6F27C6`, `fpga_top`) | ASIC SkyWater SKY130A (`maf_io`) | Analisis / Catatan Kejujuran Data |
|---|---|---|---|
| Revisi RTL inti | `src/maf_io.sv` (tidak diubah, diinstansiasi oleh `fpga_top.sv`) | `src/maf_io.sv` (identik) | Satu RTL portabel untuk kedua platform |
| Target clock | `25,0 MHz` (`40,0 ns` pada `fpga/maf_io.sdc`) | `25,0 MHz` (`40,0 ns` pada `librelane/config.json`) | Constraint periode clock selaras 1:1 |
| Pencapaian Timing / Fmax | **Belum dieksekusi** (Quartus Prime compiler tidak terpasang secara lokal) | Setup WS **`+30,065 ns`** (`max_ss`), Fmax **`370,79 MHz`** (`max_ss`) / **`682,70 MHz`** (`nom_tt`), Hold WS **`+0,117 ns`** (`min_ff`) | Tidak ada angka Fmax FPGA yang direkayasa; perlu kompilasi Quartus |
| Resource / Sel | **Quartus ALM: belum dieksekusi.** Pre-check Yosys 0.33: `20` sel generik (`19` FF termasuk 2 FF `rst_sync`, `40` I/O buffer Cyclone V, `0` DSP/BRAM/PLL) | Yosys: `71` sel (`790,76 µm²`, `17` FF). Post-PNR: `239` sel standar (`1.283,73 µm²`) dalam *die* `110 × 110 µm` (`14,91%` utilisasi) | Jumlah ALM FPGA dan sel standar ASIC tidak ekuivalen secara numerik; area ASIC didominasi kebutuhan perimeter 40 pin I/O |
| Daya | **Belum diukur** (Quartus Power Analyzer belum dijalankan) | **`47,00 µW`** pada `nom_tt_025C_1v80` (`42,6%` clock tree, `39,0%` sequential, `18,4%` combinational) | Pada modul register kecil, jaringan clock dan 17 FF mendominasi >81% daya total |
| Signoff Fisik | Proyek `.qpf`/`.qsf`/`.sdc` siap kompilasi; bitstream `.sof` belum dibuat | **GDSII selesai:** Magic DRC `0`, KLayout DRC `0`, Routing DRC `0`, LVS `0`, XOR `0`, Antenna `0`, WNS/TNS `0` | Alur ASIC tuntas 81/81 tahap tanpa pelanggaran signoff |
