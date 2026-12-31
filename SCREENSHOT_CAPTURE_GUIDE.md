# Panduan Pengambilan Screenshot Laporan — `maf_io`

**Mahasiswa:** Indah Novitasari Dwi Saputro (NIM: `101032430028`)  
**Modul Fokus:** Synchronous Input/Output Register Interface (`maf_io.sv`)  
**Referensi Format:** `Tugas Verilog to Synthesis FPGA and GDS_NailaAzZahra_101032400033_TK4806.pdf`

Dokumen ini memetakan setiap gambar dan bukti screenshot pada laporan referensi Naila Az Zahra (Gambar 1 hingga Gambar 7 serta tampilan RTL Viewer) ke artefak aktual proyek `Indah_Assignment/`.

---

## Ringkasan Pemetaan Gambar

| Gambar Referensi (Naila) | Padanan pada Proyek Indah (`maf_io`) | Status Artefak Lokal | Tool yang Digunakan |
|---|---|---|---|
| **Gambar 1** (Hal. 3) — Diagram blok fungsi & tabel modul RTL | Diagram blok internal `maf_io` (input sample register, div-by-4, output register, out_valid) | Siap dirender (Mermaid di bawah) | Mermaid / Draw.io / VS Code |
| **Gambar 2** (Hal. 4) — Grafik respons sinyal hasil ekstraksi VCD | `docs/figures/gambar2_maf_io_waveform.svg` (skenario `reset_warm_start`: `[4,8,12,16,20] -> [1,3,6,10,14]`) | **Sudah tersedia (aktual dari VCD)** | `tb/plot_vcd_svg.py` + Browser / Inkscape |
| **Gambar 3** (Hal. 5) — Screenshot waveform simulasi GTKWave | `docs/figures/gambar3_gtkwave_waveform.png` (diambil langsung dari GTKWave membuka `tb/waveform_maf_io.vcd` + `tb/maf_io_view.gtkw`) | **Sudah tersedia (aktual PNG)** | GTKWave (`.tools/.../bin/gtkwave`) |
| **Gambar 4** (Hal. 6) — Quartus `Flow Summary` | `fpga/maf_io_fpga.qpf` (Cyclone V `5CGXFC7D6F27C6`, top `fpga_top`) | Menunggu instalasi Quartus Prime Lite | Quartus Prime Lite |
| **Gambar 5** (Hal. 7) — Quartus `Slow 1100mV 85C Model Fmax Summary` | `fpga/output_files/maf_io_fpga.sta.rpt` (Timing Analyzer) | Menunggu instalasi Quartus Prime Lite | Quartus Prime Lite |
| **RTL Viewer** (Hal. 7, tidak bernomor) — Skematik `fpga_top` | `fpga_top` memperlihatkan `rst_sync[1:0]` dan blok `maf_io:u_core` | Menunggu instalasi Quartus Prime Lite | Quartus Prime Lite RTL Viewer |
| **Gambar 7** (Hal. 9) — Overview GDSII di KLayout | `librelane/gds/maf_io.gds` (dan `librelane/runs/RUN_2026-12-31_06-09-01/final/gds/maf_io.gds`); preview render tersedia di `docs/figures/maf_io_gds_render.png` | **Sudah tersedia (81/81 tahap tuntas, DRC/LVS/XOR/Antenna = 0)** | KLayout + `sky130A.lyp` |

---

## 1. Gambar 1 — Diagram Blok Fungsi `maf_io`

Pada laporan referensi halaman 3, Gambar 1 menampilkan blok fungsi sistem dengan batas *core* yang tegas beserta sinyal masukan/keluaran. Gunakan diagram Mermaid berikut (dapat dirender di [mermaid.live](https://mermaid.live), VS Code Markdown Preview, atau digambar ulang di Draw.io) lalu ekspor sebagai PNG 300 DPI:

```mermaid
flowchart LR
    subgraph EXT_IN["Antarmuka Masukan & Kontrol FSM"]
        CLK["clk / rst_n"]
        IV["in_valid (1b)"]
        IR["in_ready (1b)"]
        SI["sample_in[7:0]"]
    end

    subgraph CORE["maf_io (Synchronous I/O Register Interface)"]
        G["AND Gate\n(in_ready && in_valid)"]
        REG_IN["Input Sample Register\npending_sample[7:0]\n(8x DFF sync rst_n)"]
        DIV4["Combinational Div-by-4\ndiv4_sample = sum[9:2]\n(buang sum[1:0])"]
        REG_OUT["Output Register\nsample_out[7:0]\n(8x DFF sync rst_n)"]
        REG_VAL["Output-Valid Register\nout_valid (1x DFF)\npulsa 1 siklus"]
    end

    subgraph EXT_OUT["Datapath & Keluaran"]
        PS["pending_sample[7:0]\n(ke History & Accumulator)"]
        SUM["sum[9:0]\n(dari Running-Sum Accumulator)"]
        OEN["out_en (1b)\n(dari FSM state OUTPUT)"]
        SO["sample_out[7:0]"]
        OV["out_valid (1b)"]
    end

    IV --> G
    IR --> G
    G -->|en| REG_IN
    SI --> REG_IN
    REG_IN --> PS
    SUM --> DIV4
    DIV4 --> REG_OUT
    OEN -->|en| REG_OUT
    OEN --> REG_VAL
    REG_OUT --> SO
    REG_VAL --> OV
    CLK -.-> REG_IN
    CLK -.-> REG_OUT
    CLK -.-> REG_VAL
```

**Saran caption:** *Gambar 1. Blok fungsi modul `maf_io` (Synchronous Input/Output Register Interface).*

---

## 2. Gambar 2 — Grafik Respons Sinyal dari Ekstraksi VCD

Berbeda dari tangkapan layar GTKWave mentah, Gambar 2 pada laporan referensi (hal. 4) menampilkan grafik bersih hasil ekstraksi sinyal VCD (`sample_in`, `pending_sample`, `sample_out`, serta pulsa kontrol `rst_n`, `in_ready`, `in_valid`, `out_en`, `out_valid`).

1. Berkas vektor grafik aktual sudah dibangkitkan otomatis dari `tb/waveform_maf_io.vcd` di:
   ```text
   Indah_Assignment/docs/figures/gambar2_maf_io_waveform.svg
   ```
2. Untuk meregenerasi ulang kapan saja:
   ```bash
   cd /home/gibannn/kuliah/Projects/University/tubes_apsisdig/Indah_Assignment
   python3 tb/plot_vcd_svg.py
   ```
3. Buka `docs/figures/gambar2_maf_io_waveform.svg` di browser (Edge/Chrome di Windows via `\\wsl$\Ubuntu\home\gibannn\kuliah\Projects\University\tubes_apsisdig\Indah_Assignment\docs\figures\gambar2_maf_io_waveform.svg`) atau Inkscape, lalu simpan/screenshot sebagai PNG dengan latar putih.

**Saran caption:** *Gambar 2. Respons penangkapan sampel dan keluaran pembagian empat `maf_io` pada skenario `reset_warm_start` hasil ekstraksi VCD.*

---

## 3. Gambar 3 — Waveform Simulasi di GTKWave

Tangkapan layar aktual jendela GTKWave sudah tersimpan di **`docs/figures/gambar3_gtkwave_waveform.png`** (skenario `reset_warm_start`, `0 ns`–`1120 ns`, menampilkan `4, 8, 12, 16, 20 -> 1, 3, 6, 10, 14`).

Untuk membuka ulang atau mengambil tangkapan layar pada rentang waktu lain di WSL2 (WSLg):

1. Jalankan GTKWave menggunakan berkas preset `tb/maf_io_view.gtkw` dan skema GSettings lokal `tb/.gschemas`:
   ```bash
   cd /home/gibannn/kuliah/Projects/University/tubes_apsisdig/Indah_Assignment
   make wave
   ```
   Atau secara eksplisit:
   ```bash
   tool_dir=/home/gibannn/kuliah/Projects/University/tubes_apsisdig/.tools/ubuntu-noble-amd64/usr
   GSETTINGS_SCHEMA_DIR="$PWD/tb/.gschemas" \
   LD_LIBRARY_PATH="$tool_dir/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
     "$tool_dir/bin/gtkwave" -S tb/capture_zoom.tcl tb/waveform_maf_io.vcd tb/maf_io_view.gtkw
   ```
2. Pastikan urutan sinyal di panel `Signals` menampilkan:
   - `clk`, `rst_n`
   - `in_valid`, `in_ready`, `sample_in[7:0]`, `pending_sample[7:0]` (format *Unsigned Decimal*)
   - `sum[9:0]`, `div4_sample[7:0]`, `out_en`, `out_valid`, `sample_out[7:0]` (format *Unsigned Decimal*)
3. Pada panel `SST` (kiri atas), biarkan hierarki `tb_maf_io -> dut` terbuka seperti pada Gambar 3 Naila.
4. Atur rentang waktu (*From*–*To*) ke **`0 ns` sampai `1100 ns`** (gunakan tombol *Zoom Fit* atau tombol kaca pembesar `+`/`-`) agar urutan sampel `4, 8, 12, 16, 20` dan keluaran `1, 3, 6, 10, 14` (serta pulsa `out_valid` 1 siklus) terbaca jelas.
5. Ambil screenshot penuh jendela GTKWave (`Win + Shift + S` di Windows atau `Snipping Tool`).

**Saran caption:** *Gambar 3. Waveform simulasi `tb_maf_io` pada GTKWave (skenario `reset_warm_start`).*

---

## 4. Gambar 4 — Flow Summary Quartus Prime

*(Prasyarat: Install **Intel/Altera Quartus Prime Lite Edition** dengan dukungan perangkat **Cyclone V**, karena mesin saat ini baru memiliki Questa Starter Edition 25.1std tanpa compiler Quartus.)*

1. Buka Quartus Prime Lite, lalu klik **File -> Open Project...** dan pilih:
   ```text
   Indah_Assignment/fpga/maf_io_fpga.qpf
   ```
2. Pastikan *Top-Level Entity* adalah `fpga_top` dan perangkat adalah `Cyclone V — 5CGXFC7D6F27C6`.
3. Jalankan kompilasi penuh: **Processing -> Start Compilation** (atau CLI `quartus_sh --flow compile maf_io_fpga`).
4. Setelah seluruh tahap selesai dengan status *Successful*, buka **Compilation Report -> Flow Summary**.
5. Crop tabel **Flow Summary** yang menampilkan `Flow Status`, `Quartus Prime Version`, `Top-level Entity Name (fpga_top)`, `Family (Cyclone V)`, `Device (5CGXFC7D6F27C6)`, `Logic utilization (in ALMs)`, `Total registers`, `Total pins`, `Total block memory bits`, `Total DSP Blocks`, `Total PLLs`, dan `Total DLLs`.

**Saran caption:** *Gambar 4. Flow Summary Quartus: status Successful dan ringkasan resource FPGA `fpga_top` (`maf_io`).*

---

## 5. Gambar 5 & Tampilan RTL Viewer Quartus Prime

1. **Gambar 5 (`Fmax Summary`):**
   - Di jendela **Compilation Report**, perluas **Timing Analyzer -> Slow 1100mV 85C Model -> Fmax Summary**.
   - Crop tabel yang memperlihatkan kolom `Fmax`, `Restricted Fmax`, `Clock Name (CLOCK_25)`, dan `Note`.
   - **Saran caption:** *Gambar 5. Fmax Summary Quartus pada corner Slow 1100mV 85C untuk `CLOCK_25`.*
2. **Tampilan RTL Viewer (`fpga_top`):**
   - Klik **Tools -> Netlist Viewers -> RTL Viewer**.
   - Pastikan skematik menampilkan `fpga_top` dengan register sinkronizer reset 2-FF (`rst_sync[1..0]`) dan blok instansiasi `maf_io:u_core` beserta seluruh port I/O (`CLOCK_25`, `KEY0_RST_N`, `sample_in[7..0]`, `pending_sample[7..0]`, `sum[9..0]`, `sample_out[7..0]`, `out_valid`).
   - Klik *Fit in Window* lalu screenshot jendela RTL Viewer secara utuh (opsional: klik tanda `+` pada `maf_io:u_core` untuk tangkapan tambahan isi internal register `maf_io`).
   - **Saran caption:** *Gambar 6. Tampilan RTL Viewer hasil sintesis `fpga_top` memperlihatkan `rst_sync[1..0]` dan instansiasi `maf_io:u_core`.*

---

## 6. Gambar 7 — Overview GDSII di KLayout

Untuk menghasilkan tangkapan layar layout fisik ASIC identik dengan Gambar 7 laporan referensi (panel `Cells` kiri, area *die* tengah berlatar putih dengan label pin dan grid daya, serta panel `Layers` kanan):

1. **Instalasi KLayout GUI (jika belum terpasang di host):**
   - **WSL2 (Ubuntu + WSLg):**
     ```bash
     sudo apt update && sudo apt install -y klayout
     ```
   - **Atau Windows:** Unduh installer KLayout resmi dari [klayout.de](https://www.klayout.de/build.html).
2. **Lokasi berkas layer properties SKY130 (`sky130A.lyp`)** hasil unduhan Ciel pada run ini:
   ```text
   ~/.ciel/ciel/sky130/versions/18519922fbe66f4bb44388c662ab9bb1daa19f53/sky130A/libs.tech/klayout/tech/sky130A.lyp
   ```
3. **Buka GDSII `maf_io` bersama layer SKY130:**
   ```bash
   cd /home/gibannn/kuliah/Projects/University/tubes_apsisdig/Indah_Assignment
   lyp_file="$HOME/.ciel/ciel/sky130/versions/18519922fbe66f4bb44388c662ab9bb1daa19f53/sky130A/libs.tech/klayout/tech/sky130A.lyp"
   klayout -l "$lyp_file" librelane/gds/maf_io.gds
   ```
   *(Catatan: salinan KLayout streamout tersedia di `librelane/gds/maf_io.klayout.gds`, berkas run asli di `librelane/runs/RUN_2026-12-31_06-09-01/final/gds/maf_io.gds`, dan pratinjau render langsung dari LibreLane tersedia di `docs/figures/maf_io_gds_render.png`.)*
4. **Pengaturan tampilan KLayout agar sesuai Gambar 7 Naila:**
   - Pada panel kiri bawah `Levels`, atur rentang hierarki **`0` .. `2`** (atau tekan **`Shift + F`** / **Display -> Full Hierarchy** lalu atur batas level ke `2` agar standar sel, jalur routing, power strap, dan label pin terlihat jelas).
   - Tekan **`F2`** (*Zoom Fit*) agar seluruh area *die* (`110 × 110 µm`) memenuhi layar tengah.
   - Pastikan panel **`Cells`** (kiri, menampilkan `maf_io`) dan panel **`Layers`** (kanan) tetap terbuka, dengan latar belakang putih (*File -> Setup -> Display -> Background* = putih jika perlu).
5. Ambil screenshot jendela KLayout penuh.

**Saran caption:** *Gambar 7. Overview GDS `maf_io` pada teknologi SkyWater SKY130A di KLayout (cuplikan area layout).*
