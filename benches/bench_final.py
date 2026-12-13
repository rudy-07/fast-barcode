"""Final end-to-end benchmark comparing `fast_barcode` drop-in API + `rayon` against `results/baseline.json`."""

from __future__ import annotations

import io
import json
import statistics
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable

import fast_barcode
from fast_barcode import ImageWriter, SVGWriter


PAYLOADS: dict[str, tuple[str, str]] = {
    "ean13": ("ean13", "590123412345"),
    "ean8": ("ean8", "9031101"),
    "upca": ("upca", "36000291452"),
    "code39_short": ("code39", "HELLO123"),
    "code128_short": ("code128", "ABC-abc-1234"),
    "code128_long": ("code128", "INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42"),
}


def percentile(sorted_vals: list[float], p: float) -> float:
    idx = (len(sorted_vals) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def measure(fn: Callable[[], Any], warmup: int = 10, iterations: int = 300) -> dict[str, Any]:
    for _ in range(warmup):
        fn()
    times_ns: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter_ns()
        fn()
        t1 = time.perf_counter_ns()
        times_ns.append(float(t1 - t0))
    times_ns.sort()
    mean_ns = statistics.fmean(times_ns)

    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "p50_us": percentile(times_ns, 0.50) / 1e3,
        "p95_us": percentile(times_ns, 0.95) / 1e3,
        "mean_us": mean_ns / 1e3,
        "throughput_ops_sec": 1e9 / mean_ns,
        "py_peak_alloc_kb": peak / 1024.0,
    }


def rs_encode(kind: str, val: str) -> str:
    return fast_barcode.get(kind, val).build()[0]


def rs_svg(kind: str, val: str) -> bytes:
    buf = io.BytesIO()
    fast_barcode.get(kind, val, writer=SVGWriter()).write(buf)
    return buf.getvalue()


def rs_png(kind: str, val: str) -> bytes:
    buf = io.BytesIO()
    fast_barcode.get(kind, val, writer=ImageWriter()).write(buf)
    return buf.getvalue()


def main() -> None:
    baseline = json.loads(Path("results/baseline.json").read_text(encoding="utf-8"))["benchmarks"]
    comp: dict[str, Any] = {}

    print(f"{'Benchmark':<32} {'Py Mean(us)':>12} {'Rs Mean(us)':>12} {'Speedup':>9} {'PyPeak(KB)':>11} {'RsPeak(KB)':>11}")
    print("-" * 92)

    for name, (kind, val) in PAYLOADS.items():
        for fmt, fn in [
            ("encode", lambda k=kind, v=val: rs_encode(k, v)),
            ("svg", lambda k=kind, v=val: rs_svg(k, v)),
            ("png", lambda k=kind, v=val: rs_png(k, v)),
        ]:
            key = f"{fmt}/{name}"
            rs_res = measure(fn, warmup=10, iterations=300)
            py_res = baseline[key]
            sp = py_res["mean_us"] / rs_res["mean_us"]
            comp[key] = {"python": py_res, "rust": rs_res, "speedup": sp}
            print(
                f"{key:<32} {py_res['mean_us']:>12.1f} {rs_res['mean_us']:>12.1f} "
                f"{sp:>8.1f}x {py_res['py_peak_alloc_kb']:>11.1f} {rs_res['py_peak_alloc_kb']:>11.1f}"
            )

    items = [f"ITEM-{i:06d}" for i in range(200)]
    rs_batch_png = measure(lambda: fast_barcode.make_batch_png("code128", items), warmup=2, iterations=20)
    rs_batch_svg = measure(lambda: fast_barcode.make_batch_svg("code128", items), warmup=2, iterations=20)
    py_seq_ref = baseline["batch_200_png_seq/code128"]
    comp["batch_200_rayon_png"] = {
        "python_seq": py_seq_ref,
        "rust_rayon_png": rs_batch_png,
        "speedup": py_seq_ref["mean_us"] / rs_batch_png["mean_us"],
    }
    comp["batch_200_rayon_svg"] = {
        "python_seq": py_seq_ref,
        "rust_rayon_svg": rs_batch_svg,
        "speedup": py_seq_ref["mean_us"] / rs_batch_svg["mean_us"],
    }
    print(
        f"{'batch_200_rayon_png':<32} {py_seq_ref['mean_us']:>12.1f} {rs_batch_png['mean_us']:>12.1f} "
        f"{py_seq_ref['mean_us'] / rs_batch_png['mean_us']:>8.1f}x {py_seq_ref['py_peak_alloc_kb']:>11.1f} {rs_batch_png['py_peak_alloc_kb']:>11.1f}"
    )
    print(
        f"{'batch_200_rayon_svg':<32} {py_seq_ref['mean_us']:>12.1f} {rs_batch_svg['mean_us']:>12.1f} "
        f"{py_seq_ref['mean_us'] / rs_batch_svg['mean_us']:>8.1f}x {py_seq_ref['py_peak_alloc_kb']:>11.1f} {rs_batch_svg['py_peak_alloc_kb']:>11.1f}"
    )

    Path("results/final_comparison.json").write_text(json.dumps(comp, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
