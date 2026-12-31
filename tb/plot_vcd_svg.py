#!/usr/bin/env python3
"""Extract signals from tb/waveform_maf_io.vcd and render a clean SVG chart.

Produces docs/figures/gambar2_maf_io_waveform.svg (comparable to Gambar 2 in
Naila Az Zahra's reference report) directly from actual simulation VCD data
without requiring external Python plotting libraries.
"""

from pathlib import Path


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
                    val = 1 if val_char == "1" else 0
                    series[name].append((cur_time, val))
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


def step_polyline(points, x0, x1, y_fn, t_start, t_end):
    if not points:
        return ""
    coords = []
    # Find value active at t_start
    val = 0
    for t, v in points:
        if t <= t_start:
            val = v
        else:
            break
    span = max(1, t_end - t_start)

    def tx(t):
        return x0 + (t - t_start) / span * (x1 - x0)

    coords.append(f"{tx(t_start):.1f},{y_fn(val):.1f}")
    prev_val = val
    for t, v in points:
        if t < t_start:
            continue
        if t > t_end:
            break
        px = tx(t)
        coords.append(f"{px:.1f},{y_fn(prev_val):.1f}")
        coords.append(f"{px:.1f},{y_fn(v):.1f}")
        prev_val = v
    coords.append(f"{tx(t_end):.1f},{y_fn(prev_val):.1f}")
    return " ".join(coords)


def sample_at(points, t_query):
    val = 0
    for t, v in points:
        if t <= t_query:
            val = v
        else:
            break
    return val


def render_svg(vcd_path: Path, out_svg: Path):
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
    # reset_warm_start covers 0..1120 ns (0..1,120,000 ps)
    t_start_ps = 0
    t_end_ps = 1_120_000
    series = parse_vcd(vcd_path, sigs, t_end_ps + 40_000)

    W, H = 980, 560
    left, right = 88, 940

    # Panel 1: Analog-style data trajectories (pending_sample, sample_out, sum/4)
    p1_top, p1_bot = 68, 295
    y_max_val = 24.0

    def y_p1(v):
        clamped = max(0.0, min(y_max_val, float(v)))
        return p1_bot - (clamped / y_max_val) * (p1_bot - p1_top)

    # Panel 2: Handshake & output-valid pulses (in_ready, in_valid, out_en, out_valid)
    p2_tracks = [
        ("rst_n", prefix + "rst_n", "#334155", 335),
        ("in_ready", prefix + "in_ready", "#0f766e", 378),
        ("in_valid", prefix + "in_valid", "#2563eb", 421),
        ("out_en", prefix + "out_en", "#d97706", 464),
        ("out_valid", prefix + "out_valid", "#dc2626", 507),
    ]

    def tx(t_ps):
        return left + (t_ps - t_start_ps) / (t_end_ps - t_start_ps) * (right - left)

    # Detect actual out_valid rising edges inside window for verbatim annotations
    ov_pts = series[prefix + "out_valid"]
    annotations = []
    prev_ov = 0
    for t_ps, v in ov_pts:
        if t_start_ps <= t_ps <= t_end_ps and prev_ov == 0 and v == 1:
            out_v = sample_at(series[prefix + "sample_out"], t_ps)
            sum_v = sample_at(series[prefix + "sum"], t_ps)
            annotations.append((t_ps, out_v, sum_v))
        prev_ov = v

    # Detect pending_sample updates inside window
    ps_pts = series[prefix + "pending_sample"]
    cap_annots = []
    prev_ps = 0
    for t_ps, v in ps_pts:
        if t_start_ps < t_ps <= t_end_ps and v != prev_ps and v > 0:
            cap_annots.append((t_ps, v))
        prev_ps = v

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>',
        '  text { font-family: "DejaVu Sans", Arial, sans-serif; fill: #0f172a; }',
        '  .title { font-size: 15px; font-weight: 700; }',
        '  .sub { font-size: 11px; fill: #475569; }',
        '  .axis { font-size: 11px; fill: #334155; }',
        '  .lbl { font-size: 10.5px; font-weight: 600; }',
        '  .grid { stroke: #e2e8f0; stroke-width: 1; }',
        '</style>',
        '<text x="88" y="28" class="title">Respons Sinyal maf_io — Skenario reset_warm_start (Ekstraksi VCD Aktual)</text>',
        '<text x="88" y="46" class="sub">Sampel masuk [4, 8, 12, 16, 20] pada f_clk = 25 MHz (T = 40 ns) menghasilkan keluaran floor(sum/4) = [1, 3, 6, 10, 14]</text>',
        # Panel 1 frame
        f'<rect x="{left}" y="{p1_top}" width="{right - left}" height="{p1_bot - p1_top}" fill="#f8fafc" stroke="#94a3b8" stroke-width="1"/>',
    ]

    # Grid Y for Panel 1
    for yv in (0, 4, 8, 12, 16, 20, 24):
        yy = y_p1(yv)
        lines.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{right}" y2="{yy:.1f}" class="grid"/>')
        lines.append(f'<text x="{left - 8}" y="{yy + 4:.1f}" text-anchor="end" class="axis">{yv}</text>')

    # Grid X (every 100 ns)
    for t_ns in range(0, 1101, 100):
        xx = tx(t_ns * 1000)
        lines.append(f'<line x1="{xx:.1f}" y1="{p1_top}" x2="{xx:.1f}" y2="{p1_bot}" class="grid"/>')
        lines.append(f'<line x1="{xx:.1f}" y1="322" x2="{xx:.1f}" y2="520" class="grid"/>')
        lines.append(f'<text x="{xx:.1f}" y="538" text-anchor="middle" class="axis">{t_ns}</text>')

    lines.append(f'<text x="{(left + right) / 2:.1f}" y="555" text-anchor="middle" class="axis">Waktu simulasi (ns)</text>')
    lines.append(f'<text x="24" y="{(p1_top + p1_bot) / 2:.1f}" text-anchor="middle" transform="rotate(-90 24 {(p1_top + p1_bot) / 2:.1f})" class="axis">Nilai 8-bit (desimal)</text>')

    # Plot pending_sample and sample_out in Panel 1
    poly_in = step_polyline(series[prefix + "sample_in"], left, right, y_p1, t_start_ps, t_end_ps)
    poly_pend = step_polyline(series[prefix + "pending_sample"], left, right, y_p1, t_start_ps, t_end_ps)
    poly_out = step_polyline(series[prefix + "sample_out"], left, right, y_p1, t_start_ps, t_end_ps)

    lines.append(f'<polyline fill="none" stroke="#94a3b8" stroke-width="1.4" stroke-dasharray="5,3" points="{poly_in}"/>')
    lines.append(f'<polyline fill="none" stroke="#2563eb" stroke-width="2.2" points="{poly_pend}"/>')
    lines.append(f'<polyline fill="none" stroke="#dc2626" stroke-width="2.5" points="{poly_out}"/>')

    # Annotate captured pending_sample points
    for t_ps, v in cap_annots:
        cx, cy = tx(t_ps), y_p1(v)
        lines.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="#2563eb"/>')
        lines.append(f'<text x="{cx + 5:.1f}" y="{cy - 6:.1f}" class="lbl" fill="#1d4ed8">in={v}</text>')

    # Annotate valid sample_out points
    for t_ps, out_v, sum_v in annotations:
        cx, cy = tx(t_ps), y_p1(out_v)
        lines.append(f'<line x1="{cx:.1f}" y1="{p1_top}" x2="{cx:.1f}" y2="520" stroke="#fca5a5" stroke-width="1" stroke-dasharray="3,3"/>')
        lines.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="#dc2626"/>')
        lines.append(f'<text x="{cx + 5:.1f}" y="{cy - 6:.1f}" class="lbl" fill="#b91c1c">out={out_v} ({sum_v}/4)</text>')

    # Legend box in Panel 1
    lx, ly = 104, 78
    lines.append(f'<rect x="{lx}" y="{ly}" width="265" height="62" rx="4" fill="#ffffff" fill-opacity="0.92" stroke="#cbd5e1"/>')
    lines.append(f'<line x1="{lx+10}" y1="{ly+15}" x2="{lx+34}" y2="{ly+15}" stroke="#94a3b8" stroke-width="1.6" stroke-dasharray="5,3"/>')
    lines.append(f'<text x="{lx+42}" y="{ly+19}" class="axis">sample_in (masukan mentah)</text>')
    lines.append(f'<line x1="{lx+10}" y1="{ly+33}" x2="{lx+34}" y2="{ly+33}" stroke="#2563eb" stroke-width="2.2"/>')
    lines.append(f'<text x="{lx+42}" y="{ly+37}" class="axis">pending_sample (register masukan)</text>')
    lines.append(f'<line x1="{lx+10}" y1="{ly+51}" x2="{lx+34}" y2="{ly+51}" stroke="#dc2626" stroke-width="2.5"/>')
    lines.append(f'<text x="{lx+42}" y="{ly+55}" class="axis">sample_out (register sum[9:2])</text>')

    # Panel 2: Digital control / strobe waveforms
    lines.append(f'<rect x="{left}" y="322" width="{right - left}" height="198" fill="#f8fafc" stroke="#94a3b8" stroke-width="1"/>')
    for label, key, color, base_y in p2_tracks:
        def y_dig(v, by=base_y):
            return by - (22.0 if v else 0.0)
        poly = step_polyline(series[key], left, right, y_dig, t_start_ps, t_end_ps)
        lines.append(f'<text x="{left - 8}" y="{base_y - 6}" text-anchor="end" class="lbl" fill="{color}">{label}</text>')
        lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{poly}"/>')

    lines.append("</svg>")
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    render_svg(
        root / "tb" / "waveform_maf_io.vcd",
        root / "docs" / "figures" / "gambar2_maf_io_waveform.svg",
    )
