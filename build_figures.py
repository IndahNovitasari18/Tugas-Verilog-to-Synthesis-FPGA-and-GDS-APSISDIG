#!/usr/bin/env python3
"""Render high-resolution report figures (Gambar 1 and Gambar 2) for maf_io.

- Gambar 1: Architectural block diagram of maf_io (styled after reference report page 3).
- Gambar 2: Multi-panel VCD signal response plot from tb/waveform_maf_io.vcd
  (styled after reference report page 4).
"""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch


def parse_vcd(vcd_path: Path, target_signals: set[str], max_time_ps: int):
    id_to_name = {}
    scope = []
    series = {name: [] for name in target_signals}
    cur_time = 0
    in_header = True

    with vcd_path.open("r", encoding="ascii", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if in_header:
                if line.startswith("$scope"):
                    parts = line.split()
                    if len(parts) >= 3:
                        scope.append(parts[2])
                elif line.startswith("$upscope"):
                    if scope:
                        scope.pop()
                elif line.startswith("$var"):
                    parts = line.split()
                    if len(parts) >= 5:
                        sym = parts[3]
                        sig = parts[4]
                        full = ".".join(scope + [sig])
                        if full in target_signals:
                            id_to_name[sym] = full
                elif line.startswith("$enddefinitions"):
                    in_header = False
                continue

            if line.startswith("#"):
                cur_time = int(line[1:])
                if cur_time > max_time_ps:
                    break
            elif line[0] in ("0", "1", "x", "X", "z", "Z"):
                val_char = line[0]
                sym = line[1:]
                name = id_to_name.get(sym)
                if name is not None:
                    series[name].append((cur_time, 1 if val_char == "1" else 0))
            elif line[0] in ("b", "B"):
                parts = line.split()
                if len(parts) == 2:
                    bits = parts[0][1:]
                    sym = parts[1]
                    name = id_to_name.get(sym)
                    if name is not None:
                        val = int(bits, 2) if all(c in "01" for c in bits) else 0
                        series[name].append((cur_time, val))

    return series


def build_step_xy(points, t_start_ns: float, t_end_ns: float):
    val = 0
    for t_ps, v in points:
        if t_ps <= t_start_ns * 1000.0:
            val = v
        else:
            break
    xs = [t_start_ns]
    ys = [val]
    prev = val
    for t_ps, v in points:
        t_ns = t_ps / 1000.0
        if t_ns < t_start_ns:
            continue
        if t_ns > t_end_ns:
            break
        xs.extend([t_ns, t_ns])
        ys.extend([prev, v])
        prev = v
    xs.append(t_end_ns)
    ys.append(prev)
    return xs, ys


def sample_at_ps(points, t_query_ps: int):
    val = 0
    for t_ps, v in points:
        if t_ps <= t_query_ps:
            val = v
        else:
            break
    return val


def render_gambar1(out_path: Path):
    fig, ax = plt.subplots(figsize=(10.5, 5.1), dpi=300)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 5.1)
    ax.axis("off")

    # Styling palette matching reference report Gambar 1 (clean slate/blue/sage)
    c_core_bg = "#F8FAFC"
    c_core_edge = "#334155"
    c_blk_bg = "#E2EBF5"
    c_blk_edge = "#4A6FA5"
    c_ext_in_bg = "#EEF2F6"
    c_ext_in_edge = "#64748B"
    c_ext_out_bg = "#E6F4EA"
    c_ext_out_edge = "#3B7A57"
    c_arrow = "#1E293B"

    def box(x, y, w, h, title, subtitle="", fc=c_blk_bg, ec=c_blk_edge, lw=1.3, title_size=9.5, sub_size=8.2, bold=True):
        rect = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.04,rounding_size=0.08",
            facecolor=fc, edgecolor=ec, linewidth=lw
        )
        ax.add_patch(rect)
        if subtitle:
            ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center",
                    fontsize=title_size, fontweight="bold" if bold else "normal", color="#0F172A")
            ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center",
                    fontsize=sub_size, color="#334155")
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                    fontsize=title_size, fontweight="bold" if bold else "normal", color="#0F172A")

    def arrow(x1, y1, x2, y2, label="", lx=None, ly=None, style="-|>", ls="-", color=c_arrow, rad=0.0):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle=style, mutation_scale=12, linewidth=1.25,
            linestyle=ls, color=color,
            connectionstyle=f"arc3,rad={rad}"
        )
        ax.add_patch(arr)
        if label:
            tx = (x1 + x2) / 2 if lx is None else lx
            ty = (y1 + y2) / 2 + 0.14 if ly is None else ly
            ax.text(tx, ty, label, ha="center", va="center", fontsize=8.0, color="#1E293B",
                    bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.85))

    # Core outer container
    core = FancyBboxPatch(
        (2.45, 0.45), 5.60, 3.95,
        boxstyle="round,pad=0.04,rounding_size=0.10",
        facecolor=c_core_bg, edgecolor=c_core_edge, linewidth=1.7
    )
    ax.add_patch(core)
    ax.text(5.25, 4.18, "maf_io (core — Synchronous I/O Register Interface)", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color="#0F172A")

    # Clock & reset top entry
    arrow(5.25, 4.95, 5.25, 4.42, label="clk / rst_n (sync active-low)", lx=6.35, ly=4.74)

    # Left external block: Upstream Sensor & FSM Handshake
    box(0.20, 2.50, 1.85, 1.45, "Sumber Sampel\n& FSM IDLE", "sample_in[7:0]\nin_valid, in_ready",
        fc=c_ext_in_bg, ec=c_ext_in_edge)

    # Bottom-left external block: Accumulator & FSM OUTPUT
    box(0.20, 0.65, 1.85, 1.45, "Accumulator &\nFSM OUTPUT", "sum[9:0] (0..1020)\nout_en (1-bit)",
        fc=c_ext_in_bg, ec=c_ext_in_edge)

    # Internal blocks inside maf_io (with clean routing channels underneath)
    box(2.75, 2.95, 1.85, 0.92, "Handshake Gate", "en_in = in_ready && in_valid", fc=c_blk_bg, ec=c_blk_edge, title_size=9.2)
    box(5.25, 2.78, 2.50, 1.08, "Input Sample Register", "pending_sample[7:0]\n(8x DFF, sync rst_n)", fc=c_blk_bg, ec=c_blk_edge, title_size=9.2)

    box(2.75, 1.18, 1.85, 0.95, "Div-by-4 Logic", "div4_sample = sum[9:2]\n(buang sum[1:0])", fc=c_blk_bg, ec=c_blk_edge, title_size=9.2)
    box(5.25, 1.42, 2.50, 0.88, "Output Sample Register", "sample_out[7:0] (8x DFF)\nhold saat out_en = 0", fc=c_blk_bg, ec=c_blk_edge, title_size=9.0)
    box(5.25, 0.58, 2.50, 0.64, "Output-Valid Register", "out_valid (1x DFF, pulsa 1 siklus)", fc=c_blk_bg, ec=c_blk_edge, title_size=8.9)

    # Right external blocks: Downstream datapath & output consumer
    box(8.50, 2.78, 1.80, 1.08, "Datapath Core", "History & ADD_NEW\npending_sample[7:0]", fc=c_ext_out_bg, ec=c_ext_out_edge, title_size=9.2)
    box(8.50, 0.82, 1.80, 1.32, "Keluaran Filter", "sample_out[7:0]\nout_valid (1-bit)", fc=c_ext_out_bg, ec=c_ext_out_edge, title_size=9.2)

    # Connections — Input path (orthogonal, zero text overlap)
    arrow(2.07, 3.45, 2.73, 3.45, label="in_valid, in_ready", lx=2.36, ly=3.70)
    # Orthogonal channel below Handshake Gate for sample_in[7:0]
    ax.plot([2.07, 2.28, 2.28, 4.92, 4.92], [2.72, 2.72, 2.56, 2.56, 3.00], color=c_arrow, linewidth=1.25)
    arrow(4.90, 3.00, 5.23, 3.00)
    ax.text(3.68, 2.42, "sample_in[7:0]", ha="center", va="center", fontsize=8.0, color="#1E293B",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#F8FAFC", edgecolor="none"))
    arrow(4.62, 3.45, 5.23, 3.45, label="en_in", lx=4.92, ly=3.64)
    arrow(7.77, 3.32, 8.48, 3.32, label="8b", lx=8.12, ly=3.50)

    # Connections — Output path (orthogonal channel below Div-by-4 Logic for out_en)
    arrow(2.07, 1.66, 2.73, 1.66, label="sum[9:0]", lx=2.38, ly=1.86)
    arrow(4.62, 1.85, 5.23, 1.85, label="sum[9:2]", lx=4.92, ly=2.05)
    ax.plot([2.07, 4.92], [0.88, 0.88], color=c_arrow, linewidth=1.25)
    arrow(4.90, 0.88, 5.23, 0.88)
    ax.plot([4.92, 4.92], [0.88, 1.56], color=c_arrow, linewidth=1.25)
    arrow(4.90, 1.56, 5.23, 1.56)
    ax.text(3.65, 0.72, "out_en", ha="center", va="center", fontsize=8.0, color="#1E293B",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#F8FAFC", edgecolor="none"))
    arrow(7.77, 1.82, 8.48, 1.68, label="8b", lx=8.12, ly=1.94)
    arrow(7.77, 0.90, 8.48, 1.15, label="1b", lx=8.12, ly=0.86)

    fig.tight_layout(pad=0.2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def render_gambar2(vcd_path: Path, out_path: Path):
    prefix = "tb_maf_io.dut."
    sigs = {
        prefix + "rst_n",
        prefix + "in_valid",
        prefix + "in_ready",
        prefix + "sample_in",
        prefix + "pending_sample",
        prefix + "sum",
        prefix + "out_en",
        prefix + "out_valid",
        prefix + "sample_out",
    }
    t_end_ns = 1120.0
    series = parse_vcd(vcd_path, sigs, int(t_end_ns * 1000) + 40_000)

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(9.6, 4.9), dpi=300, sharex=True,
        gridspec_kw={"height_ratios": [2.2, 1.15], "hspace": 0.14}
    )

    x_in, y_in = build_step_xy(series[prefix + "sample_in"], 0.0, t_end_ns)
    x_pend, y_pend = build_step_xy(series[prefix + "pending_sample"], 0.0, t_end_ns)
    x_out, y_out = build_step_xy(series[prefix + "sample_out"], 0.0, t_end_ns)

    ax1.plot(x_in, y_in, linestyle="--", linewidth=1.2, color="#64748B", label="Masukan mentah (sample_in)")
    ax1.plot(x_pend, y_pend, linewidth=1.9, color="#2563EB", label="Register masukan (pending_sample)")
    ax1.plot(x_out, y_out, linewidth=2.2, color="#1E3A5F", label="Keluaran ter-registrasi (sample_out = sum[9:2])")

    # Mark exact actual out_valid rising edges
    prev_ov = 0
    for t_ps, v in series[prefix + "out_valid"]:
        if 0 <= t_ps <= int(t_end_ns * 1000) and prev_ov == 0 and v == 1:
            t_ns = t_ps / 1000.0
            out_v = sample_at_ps(series[prefix + "sample_out"], t_ps)
            sum_v = sample_at_ps(series[prefix + "sum"], t_ps)
            ax1.axvline(t_ns, color="#DC2626", linestyle=":", linewidth=0.9, alpha=0.65)
            ax2.axvline(t_ns, color="#DC2626", linestyle=":", linewidth=0.9, alpha=0.65)
            ax1.plot(t_ns, out_v, marker="o", markersize=4.5, color="#DC2626")
            ax1.annotate(
                f"out={out_v}\n({sum_v}/4)",
                xy=(t_ns, out_v), xytext=(t_ns + 14, out_v + 1.8),
                fontsize=7.6, color="#991B1B", fontweight="bold"
            )
        prev_ov = v

    ax1.set_ylabel("Nilai 8-bit (desimal)", fontsize=9.5)
    ax1.set_ylim(-1.0, 24.5)
    ax1.set_yticks([0, 4, 8, 12, 16, 20, 24])
    ax1.grid(True, linestyle="-", linewidth=0.5, color="#E2E8F0")
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white", framealpha=0.95)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Bottom panel: key control & strobe signals
    x_ov, y_ov = build_step_xy(series[prefix + "out_valid"], 0.0, t_end_ns)
    x_ir, y_ir = build_step_xy(series[prefix + "in_ready"], 0.0, t_end_ns)
    x_rn, y_rn = build_step_xy(series[prefix + "rst_n"], 0.0, t_end_ns)

    ax2.plot(x_ov, y_ov, linewidth=1.8, color="#DC2626", label="out_valid (1 siklus)")
    ax2.plot(x_ir, [v * 0.92 for v in y_ir], linewidth=1.3, linestyle="--", color="#0F766E", label="in_ready (IDLE)")
    ax2.plot(x_rn, [v * 1.04 for v in y_rn], linewidth=1.1, linestyle=":", color="#475569", label="rst_n")

    ax2.set_ylabel("Sinyal Kontrol", fontsize=9.5)
    ax2.set_xlabel("Waktu simulasi (ns)", fontsize=9.5)
    ax2.set_ylim(-0.15, 1.32)
    ax2.set_yticks([0, 1])
    ax2.set_xlim(0, t_end_ns)
    ax2.grid(True, linestyle="-", linewidth=0.5, color="#E2E8F0")
    ax2.legend(loc="upper right", ncol=3, fontsize=7.8, frameon=True, facecolor="white", framealpha=0.95)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.35)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def render_gambar4_fpga_summary(out_path: Path):
    """Render honest Cyclone V Synthesis Summary panel from Yosys 0.72 + ABC9 log."""
    rows = [
        ("Synthesis Status", "Successful — Yosys 0.72 (synth_intel_alm -family cyclonev; 0 problems)"),
        ("Quartus Fitter / STA Status", "Not Executed Locally (quartus_sh compiler not installed on host)"),
        ("Project / Revision Name", "maf_io_fpga"),
        ("Top-level Entity Name", "fpga_top (instantiates unmodified maf_io:u_core)"),
        ("Target Family", "Cyclone V"),
        ("Target Device", "5CGXFC7D6F27C6"),
        ("Timing Constraint (SDC)", "CLOCK_25 = 25.00 MHz (period 40.000 ns) — fpga/maf_io.sdc"),
        ("Combinational ALUTs (ABC9)", "2 ALUTs (1 MISTRAL_ALUT2, 1 MISTRAL_ALUT3) + 1 MISTRAL_NOT (< 1% of 56,480 ALMs)"),
        ("Total registers (MISTRAL_FF)", "19 (17 maf_io core + 2 rst_sync synchronizer)"),
        ("Global clock buffers", "1 MISTRAL_CLKBUF (CLOCK_25)"),
        ("Total pins (I/O buffers)", "40 / 378 (11 %) — 23 MISTRAL_IB inputs, 17 MISTRAL_OB outputs"),
        ("Total block memory bits", "0 / 7,024,640 (0 %)"),
        ("Total DSP Blocks", "0 / 156 (0 %)"),
        ("Total PLLs / DLLs", "0 / 16 (0 %)  |  0 / 4 (0 %)"),
    ]

    fig, ax = plt.subplots(figsize=(10.2, 4.85), dpi=300)
    ax.set_xlim(0, 10.2)
    ax.set_ylim(0, len(rows) + 1.55)
    ax.axis("off")

    # Header bar (clean slate-blue, clearly labeled as Yosys 0.72 Cyclone V summary)
    top_y = len(rows) + 0.55
    ax.add_patch(plt.Rectangle((0.05, top_y), 10.10, 0.85, facecolor="#2B5B84", edgecolor="#1E3A5F", linewidth=1.0))
    ax.text(0.22, top_y + 0.54, "Cyclone V Synthesis Summary — Yosys 0.72 + ABC9 (Quartus Fitter Pending)",
            color="white", fontsize=10.5, fontweight="bold", va="center")
    ax.text(0.22, top_y + 0.20, "Source: Indah_Assignment/fpga/reports/yosys072_cyclonev_alm_synth.log  |  Target: 5CGXFC7D6F27C6",
            color="#DBEAFE", fontsize=8.0, va="center")

    # Table body
    ax.add_patch(plt.Rectangle((0.05, 0.10), 10.10, len(rows) + 0.45, facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=0.9))
    for i, (k, v) in enumerate(rows):
        y = len(rows) - 1 - i + 0.28
        bg = "#F8FAFC" if i % 2 == 0 else "#FFFFFF"
        if "Quartus Fitter" in k:
            bg = "#FEF3C7"
        ax.add_patch(plt.Rectangle((0.06, y - 0.18), 10.08, 0.96, facecolor=bg, edgecolor="none"))
        ax.plot([0.05, 10.15], [y - 0.18, y - 0.18], color="#E2E8F0", linewidth=0.5)
        ax.text(0.22, y + 0.28, k, fontsize=8.8, fontweight="bold" if i < 2 else "normal", color="#0F172A", va="center")
        v_color = "#92400E" if "Quartus Fitter" in k else ("#065F46" if i == 0 else "#1E293B")
        ax.text(3.35, y + 0.28, v, fontsize=8.8, fontweight="bold" if i < 2 else "normal", color=v_color, va="center")

    ax.plot([3.20, 3.20], [0.10, top_y], color="#CBD5E1", linewidth=0.7)
    fig.tight_layout(pad=0.15)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def render_gambar5_fpga_timing(out_path: Path):
    """Render honest FPGA Clock Constraint & Timing STA Status Summary panel."""
    fig, ax = plt.subplots(figsize=(10.2, 1.55), dpi=300)
    ax.set_xlim(0, 10.2)
    ax.set_ylim(0, 2.35)
    ax.axis("off")

    # Header bar
    ax.add_patch(plt.Rectangle((0.05, 1.68), 10.10, 0.58, facecolor="#2B5B84", edgecolor="#1E3A5F", linewidth=1.0))
    ax.text(0.20, 1.97, "FPGA Clock Constraint & Timing Summary (fpga/maf_io.sdc — Quartus Slow 1100mV 85C STA Pending)",
            color="white", fontsize=9.4, fontweight="bold", va="center")

    cols = [
        (0.05, 0.45, "#"),
        (0.50, 1.45, "Clock Name"),
        (1.95, 1.45, "SDC Target Freq"),
        (3.40, 1.35, "SDC Period"),
        (4.75, 2.20, "Mapped Logic Depth"),
        (6.95, 3.20, "Slow 1100mV 85C Fmax (Quartus STA)"),
    ]
    vals = ["1", "CLOCK_25", "25.00 MHz", "40.000 ns", "1 ALUT (handshake / sync rst)", "Pending Quartus STA (not installed)"]

    # Column header row
    for (x, w, h) in cols:
        ax.add_patch(plt.Rectangle((x, 1.00), w, 0.68, facecolor="#E2E8F0", edgecolor="#94A3B8", linewidth=0.8))
        ax.text(x + w / 2, 1.34, h, fontsize=8.3, fontweight="bold", color="#0F172A", ha="center", va="center")

    # Data row
    for idx, ((x, w, _), val) in enumerate(zip(cols, vals)):
        bg = "#FEF3C7" if idx == 5 else "#FFFFFF"
        fg = "#92400E" if idx == 5 else "#0F172A"
        ax.add_patch(plt.Rectangle((x, 0.25), w, 0.75, facecolor=bg, edgecolor="#94A3B8", linewidth=0.8))
        ax.text(x + w / 2, 0.625, val, fontsize=8.4, fontweight="bold" if idx in (1, 5) else "normal",
                color=fg, ha="center", va="center")

    fig.tight_layout(pad=0.12)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def render_gambar6_rtl_viewer(raw_dot_png: Path, out_path: Path):
    """Frame the actual Yosys 0.72 + Graphviz fpga_top RTL schematic cleanly."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(raw_dot_png).convert("RGB")
    iw, ih = img.size
    pad = 24
    hdr_h = 58
    ftr_h = 34
    cw = max(iw + 2 * pad, 1200)
    ch = hdr_h + ih + 2 * pad + ftr_h

    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # Outer border
    draw.rectangle([0, 0, cw - 1, ch - 1], outline=(100, 116, 139), width=2)
    # Header bar
    draw.rectangle([2, 2, cw - 3, hdr_h], fill=(30, 58, 95))
    # Footer status bar
    draw.rectangle([2, ch - ftr_h, cw - 3, ch - 3], fill=(241, 245, 249))
    draw.line([2, ch - ftr_h, cw - 3, ch - ftr_h], fill=(203, 213, 225), width=1)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    draw.text((20, 16), "RTL Netlist Schematic (Yosys 0.72 + Graphviz) — Indah_Assignment/fpga/fpga_top.sv",
              fill=(255, 255, 255), font=font_title)
    draw.text((20, ch - ftr_h + 8),
              "Top: fpga_top  |  Hierarchy: 2-FF reset synchronizer (rst_sync[1:0]) + unmodified core maf_io:u_core  |  40 I/O bits",
              fill=(51, 65, 85), font=font_sub)

    ox = (cw - iw) // 2
    oy = hdr_h + pad
    canvas.paste(img, (ox, oy))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    render_gambar1(root / "docs" / "figures" / "gambar1_blok_fungsi_maf_io.png")
    render_gambar2(
        root / "tb" / "waveform_maf_io.vcd",
        root / "docs" / "figures" / "gambar2_respons_vcd_maf_io.png",
    )
    render_gambar4_fpga_summary(root / "docs" / "figures" / "gambar4_fpga_flow_summary.png")
    render_gambar5_fpga_timing(root / "docs" / "figures" / "gambar5_fpga_timing_summary.png")
    raw_rtl = root / "fpga" / "reports" / "fpga_top_rtl.png"
    if raw_rtl.exists():
        render_gambar6_rtl_viewer(raw_rtl, root / "docs" / "figures" / "gambar6_fpga_rtl_viewer.png")
    print("Generated all figures (gambar1, gambar2, gambar4, gambar5, gambar6) successfully.")
