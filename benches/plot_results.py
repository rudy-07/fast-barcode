"""Generate clean, publication-quality charts from benchmark JSON results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

RESULTS_DIR = Path("results")
CHARTS_DIR = RESULTS_DIR / "charts"

BG_COLOR = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#475569"
GRID_COLOR = "#E2E8F0"
PY_COLOR = "#F43F5E"
PY_LIGHT = "#FDA4AF"
RS_COLOR = "#2563EB"
RS_FAST = "#0EA5E9"
ACCENT_GREEN = "#10B981"

FOOTER = "Env: Python 3.11.9 | python-barcode 0.16.1 | Rust 1.98.1 + PyO3 0.23 (--release) | 12 logical CPUs | Windows"


def setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": BG_COLOR,
            "axes.facecolor": CARD_BG,
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.5,
            "axes.labelcolor": TEXT_DARK,
            "xtick.color": TEXT_MUTED,
            "ytick.color": TEXT_MUTED,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
            "legend.frameon": True,
            "legend.facecolor": CARD_BG,
            "legend.edgecolor": "#E2E8F0",
            "legend.fontsize": 9.5,
        }
    )


def style_ax(ax: plt.Axes, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, linestyle="--", linewidth=0.7, color=GRID_COLOR, alpha=0.9, zorder=0)
    ax.set_axisbelow(True)


def fmt_us(us: float) -> str:
    if us >= 1_000_000:
        return f"{us / 1e6:.2f} s"
    if us >= 1_000:
        return f"{us / 1e3:.2f} ms"
    return f"{us:.1f} us"


def load_json(name: str) -> dict[str, Any]:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def chart_1_component_speedups() -> None:
    c1 = load_json("component1_encoders.json")
    c2 = load_json("component2_render.json")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.2))
    fig.suptitle(
        "Component-by-Component Speedups: Rust `fast_barcode` vs `python-barcode`",
        fontsize=16,
        fontweight="bold",
        color=TEXT_DARK,
        y=0.97,
    )
    fig.text(
        0.5,
        0.92,
        "Higher is better - isolated encoding speedups (left) and end-to-end native SVG/PNG rendering (right)",
        ha="center",
        fontsize=10.5,
        color=TEXT_MUTED,
    )

    # Left: Component 1 Encoders
    style_ax(ax1, "x")
    c1_items = [
        ("EAN-13 (95 mods)", c1["ean13"]),
        ("EAN-8 (67 mods)", c1["ean8"]),
        ("UPC-A (95 mods)", c1["upca"]),
        ("Code39 (HELLO123)", c1["code39_short"]),
        ("Code128 (short)", c1["code128_short"]),
        ("Code128 (long, 46 chars)", c1["code128_long"]),
    ]
    y1 = np.arange(len(c1_items))
    sp1 = [it[1]["speedup"] for it in c1_items]
    bars1 = ax1.barh(y1, sp1, height=0.56, color=RS_COLOR, zorder=3)
    ax1.set_yticks(y1)
    ax1.set_yticklabels([it[0] for it in c1_items])
    ax1.invert_yaxis()
    ax1.set_xlabel("Speedup Multiplier (x)")
    ax1.set_title("Component 1: Symbology Encoders", loc="left", pad=10)
    ax1.set_xlim(0, max(sp1) * 1.48)
    for bar, (_, d) in zip(bars1, c1_items):
        ax1.text(
            bar.get_width() + max(sp1) * 0.025,
            bar.get_y() + bar.get_height() / 2,
            f"{d['speedup']:.1f}x ({fmt_us(d['python']['mean_us'])} -> {fmt_us(d['rust']['mean_us'])})",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
            color=TEXT_DARK,
        )

    # Right: Component 2 Renderers
    style_ax(ax2, "x")
    c2_items = [
        ("SVG EAN-13", c2["svg/ean13"]),
        ("PNG EAN-13", c2["png/ean13"]),
        ("SVG Code39", c2["svg/code39_short"]),
        ("PNG Code128 (short)", c2["png/code128_short"]),
        ("SVG Code128 (long)", c2["svg/code128_long"]),
        ("PNG Code128 (long)", c2["png/code128_long"]),
    ]
    y2 = np.arange(len(c2_items))
    sp2 = [it[1]["speedup"] for it in c2_items]
    bars2 = ax2.barh(y2, sp2, height=0.56, color=ACCENT_GREEN, zorder=3)
    ax2.set_yticks(y2)
    ax2.set_yticklabels([it[0] for it in c2_items])
    ax2.invert_yaxis()
    ax2.set_xlabel("Speedup Multiplier (x)")
    ax2.set_title("Component 2: Native SVG & 1-bit PNG Renderers", loc="left", pad=10)
    ax2.set_xlim(0, max(sp2) * 1.52)
    for bar, (_, d) in zip(bars2, c2_items):
        ax2.text(
            bar.get_width() + max(sp2) * 0.025,
            bar.get_y() + bar.get_height() / 2,
            f"{d['speedup']:.1f}x ({fmt_us(d['python']['mean_us'])} -> {fmt_us(d['rust']['mean_us'])})",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
            color=TEXT_DARK,
        )

    fig.text(0.5, 0.015, FOOTER, ha="center", fontsize=8.5, color=TEXT_MUTED)
    plt.tight_layout(rect=[0.01, 0.045, 0.99, 0.89])
    fig.savefig(CHARTS_DIR / "01_component_speedups.png", dpi=300)
    plt.close(fig)


def chart_2_end_to_end_latency() -> None:
    fin = load_json("final_comparison.json")
    c2 = load_json("component2_render.json")

    groups = [
        ("EAN-13", "ean13"),
        ("Code39", "code39_short"),
        ("Code128 (short)", "code128_short"),
        ("Code128 (long)", "code128_long"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.2))
    fig.suptitle(
        "End-to-End Mean Latency: `python-barcode` vs Rust `fast_barcode`",
        fontsize=16,
        fontweight="bold",
        color=TEXT_DARK,
        y=0.97,
    )
    fig.text(
        0.5,
        0.92,
        "Lower is better (log scale) - drop-in `fast_barcode.get()` class and direct native API",
        ha="center",
        fontsize=10.5,
        color=TEXT_MUTED,
    )

    for ax, fmt, title in [
        (ax1, "svg", "SVG Rendering Latency (us, log scale)"),
        (ax2, "png", "1-bit PNG Rendering Latency (us, log scale)"),
    ]:
        style_ax(ax, "y")
        x = np.arange(len(groups))
        w = 0.26
        py_vals = [fin[f"{fmt}/{g[1]}"]["python"]["mean_us"] for g in groups]
        rs_cls = [fin[f"{fmt}/{g[1]}"]["rust"]["mean_us"] for g in groups]
        rs_dir = [c2[f"{fmt}/{g[1]}"]["rust"]["mean_us"] for g in groups]

        b1 = ax.bar(x - w, py_vals, width=w, label="Pure Python (`python-barcode`)", color=PY_COLOR, zorder=3)
        b2 = ax.bar(x, rs_cls, width=w, label="Rust Drop-in (`fast_barcode.get()`)", color=RS_COLOR, zorder=3)
        b3 = ax.bar(x + w, rs_dir, width=w, label=f"Rust Direct (`make_{fmt}`)", color=RS_FAST, zorder=3)

        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels([g[0] for g in groups])
        ax.set_ylabel("Mean Latency (us, log scale)")
        ax.set_title(title, loc="left", pad=10)
        ax.set_ylim(5, max(py_vals) * 3.5)
        ax.legend(loc="upper left", fontsize=8.5)

        for bars in (b1, b2, b3):
            for bar in bars:
                h = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    h * 1.15,
                    fmt_us(h),
                    ha="center",
                    va="bottom",
                    fontsize=7.8,
                    fontweight="bold",
                    color=TEXT_DARK,
                )

    fig.text(0.5, 0.015, FOOTER, ha="center", fontsize=8.5, color=TEXT_MUTED)
    plt.tight_layout(rect=[0.01, 0.045, 0.99, 0.89])
    fig.savefig(CHARTS_DIR / "02_end_to_end_latency.png", dpi=300)
    plt.close(fig)


def chart_3_throughput_and_batch() -> None:
    base = load_json("baseline.json")["benchmarks"]
    fin = load_json("final_comparison.json")
    c2 = load_json("component2_render.json")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.2), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.suptitle(
        "Throughput & Multi-Core Batch Scaling (200 Code128 Barcodes)",
        fontsize=16,
        fontweight="bold",
        color=TEXT_DARK,
        y=0.97,
    )
    fig.text(
        0.5,
        0.92,
        "Left: single-barcode throughput (ops/sec, higher is better) | Right: 200-barcode batch wall time (ms, lower is better)",
        ha="center",
        fontsize=10.5,
        color=TEXT_MUTED,
    )

    style_ax(ax1, "y")
    labels = ["EAN-13\nSVG", "EAN-13\nPNG", "Code128 (short)\nPNG", "Code128 (long)\nPNG"]
    keys = ["svg/ean13", "png/ean13", "png/code128_short", "png/code128_long"]
    py_ops = [fin[k]["python"]["throughput_ops_sec"] for k in keys]
    rs_cls_ops = [fin[k]["rust"]["throughput_ops_sec"] for k in keys]
    rs_dir_ops = [c2[k]["rust"]["ops_sec"] for k in keys]

    x = np.arange(len(labels))
    w = 0.26
    b1 = ax1.bar(x - w, py_ops, width=w, label="Python `python-barcode`", color=PY_COLOR, zorder=3)
    b2 = ax1.bar(x, rs_cls_ops, width=w, label="Rust `fast_barcode.get()`", color=RS_COLOR, zorder=3)
    b3 = ax1.bar(x + w, rs_dir_ops, width=w, label="Rust direct (`make_svg`/`make_png`)", color=RS_FAST, zorder=3)

    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Throughput (barcodes / sec, log scale)")
    ax1.set_title("Single-Thread Throughput (barcodes/sec)", loc="left", pad=10)
    ax1.set_ylim(10, max(rs_dir_ops) * 18.0)
    ax1.legend(loc="upper right", fontsize=8.5)

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                h * 1.15,
                f"{h:,.0f}",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color=TEXT_DARK,
            )

    style_ax(ax2, "x")
    batch_labels = [
        "Python Sequential\n(200 PNGs)",
        "Python 12-Thread\n(200 PNGs)",
        "Rust 12-Thread Pool\n(`make_png`, 200 PNGs)",
        "Rust `rayon` 12-Core\n(200 PNGs)",
        "Rust `rayon` 12-Core\n(200 SVGs)",
    ]
    batch_ms = [
        base["batch_200_png_seq/code128"]["mean_us"] / 1e3,
        base["batch_200_png_threads_12w/code128"]["mean_us"] / 1e3,
        c2["batch_200_png_12w"]["rust"]["mean_us"] / 1e3,
        fin["batch_200_rayon_png"]["rust_rayon_png"]["mean_us"] / 1e3,
        fin["batch_200_rayon_svg"]["rust_rayon_svg"]["mean_us"] / 1e3,
    ]
    batch_colors = [PY_COLOR, PY_LIGHT, RS_FAST, RS_COLOR, ACCENT_GREEN]

    yb = np.arange(len(batch_labels))
    bars2 = ax2.barh(yb, batch_ms, height=0.55, color=batch_colors, zorder=3)
    ax2.set_yticks(yb)
    ax2.set_yticklabels(batch_labels)
    ax2.invert_yaxis()
    ax2.set_xlabel("Total Wall Time for 200 Barcodes (ms)")
    ax2.set_title("200-Barcode Batch Execution Time (ms)", loc="left", pad=10)
    ax2.set_xlim(0, max(batch_ms) * 1.32)

    for bar, ms in zip(bars2, batch_ms):
        ops = 200_000.0 / ms
        ax2.text(
            bar.get_width() + max(batch_ms) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{ms:.2f} ms ({ops:,.0f} /s)",
            va="center",
            ha="left",
            fontsize=8.6,
            fontweight="bold",
            color=TEXT_DARK,
        )

    fig.text(0.5, 0.015, FOOTER, ha="center", fontsize=8.5, color=TEXT_MUTED)
    plt.tight_layout(rect=[0.01, 0.045, 0.99, 0.89])
    fig.savefig(CHARTS_DIR / "03_throughput_and_batch_scaling.png", dpi=300)
    plt.close(fig)


def chart_4_memory_reduction() -> None:
    fin = load_json("final_comparison.json")

    cases = [
        ("EAN-13\nSVG", "svg/ean13"),
        ("EAN-13\nPNG", "png/ean13"),
        ("Code39\nSVG", "svg/code39_short"),
        ("Code128 (short)\nSVG", "svg/code128_short"),
        ("Code128 (long)\nSVG", "svg/code128_long"),
        ("Code128 (long)\nPNG", "png/code128_long"),
    ]

    py_mem = [fin[k]["python"]["py_peak_alloc_kb"] for _, k in cases]
    rs_mem = [fin[k]["rust"]["py_peak_alloc_kb"] for _, k in cases]

    fig, ax = plt.subplots(figsize=(13.5, 6.0))
    style_ax(ax, "y")

    fig.suptitle(
        "Python Heap Peak Allocation (`tracemalloc` KB): `python-barcode` vs `fast_barcode`",
        fontsize=15.5,
        fontweight="bold",
        color=TEXT_DARK,
        y=0.97,
    )
    fig.text(
        0.5,
        0.915,
        "Lower is better - Rust performs encoding, SVG path merging, and PNG compression off the Python heap",
        ha="center",
        fontsize=10.5,
        color=TEXT_MUTED,
    )

    x = np.arange(len(cases))
    w = 0.34
    b1 = ax.bar(x - w / 2, py_mem, width=w, label="Pure Python (`python-barcode`)", color=PY_COLOR, zorder=3)
    b2 = ax.bar(x + w / 2, rs_mem, width=w, label="Rust (`fast_barcode`)", color=ACCENT_GREEN, zorder=3)

    ax.set_xticks(x)
    ax.set_xticklabels([c[0] for c in cases])
    ax.set_ylabel("Peak Python Heap Allocation (KB)")
    ax.set_ylim(0, max(py_mem) * 1.18)
    ax.legend(loc="upper left")

    for bar in b1:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + max(py_mem) * 0.015,
            f"{h:,.1f} KB",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=TEXT_DARK,
        )
    for bar, py_v in zip(b2, py_mem):
        h = bar.get_height()
        red = (1.0 - h / py_v) * 100.0
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + max(py_mem) * 0.015,
            f"{h:,.1f} KB\n(-{red:.0f}%)",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color="#065F46",
        )

    fig.text(0.5, 0.015, FOOTER, ha="center", fontsize=8.5, color=TEXT_MUTED)
    plt.tight_layout(rect=[0.01, 0.045, 0.99, 0.89])
    fig.savefig(CHARTS_DIR / "04_python_memory_reduction.png", dpi=300)
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    setup_style()
    chart_1_component_speedups()
    chart_2_end_to_end_latency()
    chart_3_throughput_and_batch()
    chart_4_memory_reduction()
    for p in sorted(CHARTS_DIR.glob("*.png")):
        print(f"Generated: {p} ({p.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
