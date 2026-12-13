"""Matplotlib preview figure for the README (optional dependency).

Left: XY toolpath (rapids dashed red, cuts coloured). Right: Z profile and
per-segment time against cumulative distance. Every number in the figure
comes from the same SimulationResult the CLI reports.
"""
from __future__ import annotations

from .interpreter import SimulationResult

_COLOURS = {"rapid": "#c0392b", "linear": "#1d6fb8",
            "arc_cw": "#20a145", "arc_ccw": "#7d3c98"}


def make_preview(result: SimulationResult, out_path: str) -> str:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s = result.summary()
    fig, (ax_xy, ax_z) = plt.subplots(1, 2, figsize=(12, 5.2),
                                      gridspec_kw={"width_ratios": [1.15, 1]})
    for seg in result.segments:
        xs = [p.x for p in seg.points]
        ys = [p.y for p in seg.points]
        style = "--" if seg.kind == "rapid" else "-"
        ax_xy.plot(xs, ys, style, color=_COLOURS[seg.kind], lw=1.3)
    ax_xy.set_aspect("equal", adjustable="datalim")
    ax_xy.set_xlabel("X (mm)")
    ax_xy.set_ylabel("Y (mm)")
    ax_xy.set_title(f"{result.source_name}: XY toolpath\n"
                    f"cut {s['cut_distance_mm']:.1f} mm, rapid "
                    f"{s['rapid_distance_mm']:.1f} mm")
    ax_xy.grid(alpha=0.3)

    dist, zs, times, mids = 0.0, [], [], []
    cum = [0.0]
    zvals = [result.segments[0].start.z] if result.segments else [0.0]
    for seg in result.segments:
        seg_len = seg.length_mm
        for a, b in zip(seg.points, seg.points[1:]):
            dist += a.distance_to(b) * (seg_len / max(seg.xy_length_mm, 1e-9)
                                        if seg.kind.startswith("arc") else 1.0)
            cum.append(dist)
            zvals.append(b.z)
        times.append(seg.time_s)
        mids.append(dist - seg_len / 2.0)
    ax_z.plot(cum, zvals, color="#1d6fb8", lw=1.4, label="Z profile (mm)")
    ax_z.set_xlabel("cumulative path distance (mm)")
    ax_z.set_ylabel("Z (mm)", color="#1d6fb8")
    ax_z.grid(alpha=0.3)
    ax_t = ax_z.twinx()
    ax_t.bar(mids, times, width=max(s["total_distance_mm"] / 90.0, 0.5),
             color="#e67e22", alpha=0.55, label="segment time (s)")
    ax_t.set_ylabel("segment time (s)", color="#e67e22")
    ax_z.set_title(f"Z profile + segment times\n"
                   f"total {s['total_time_s']:.2f} s, removed "
                   f"{s['material_removed_mm3']:.0f} mm$^3$ (estimate)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path
