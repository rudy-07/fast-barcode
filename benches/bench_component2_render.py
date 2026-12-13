"""Component 2 benchmark: End-to-end SVG, PNG, and multi-threaded batch (`python-barcode` vs `fast_barcode`)."""

from __future__ import annotations

import io
import json
import os
import statistics
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

import barcode
import fast_barcode._native as native
from barcode.writer import ImageWriter, SVGWriter


def percentile(sorted_vals: list[float], p: float) -> float:
    idx = (len(sorted_vals) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def measure(fn: Callable[[], Any], warmup: int = 5, iterations: int = 100) -> dict[str, Any]:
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
        "ops_sec": 1e9 / mean_ns,
        "py_peak_kb": peak / 1024.0,
    }


def py_svg(kind: str, val: str) -> bytes:
    buf = io.BytesIO()
    barcode.get(kind, val, writer=SVGWriter()).write(buf)
    return buf.getvalue()


def py_png(kind: str, val: str) -> bytes:
    buf = io.BytesIO()
    barcode.get(kind, val, writer=ImageWriter()).write(buf)
    return buf.getvalue()


def main() -> None:
    payloads = [
        ("ean13", "ean13", "590123412345", 150),
        ("ean8", "ean8", "9031101", 150),
        ("upca", "upca", "36000291452", 150),
        ("code39_short", "code39", "HELLO123", 150),
        ("code128_short", "code128", "ABC-abc-1234", 150),
        ("code128_long", "code128", "INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42", 80),
    ]

    out: dict[str, Any] = {}
    print(f"{'Benchmark':<24} {'Py Mean(us)':>12} {'Rs Mean(us)':>12} {'Speedup':>9} {'PyPeak(KB)':>11} {'RsPeak(KB)':>11}")
    print("-" * 84)
    for name, kind, val, iters in payloads:
        for fmt, py_fn, rs_fn in [
            ("svg", lambda k=kind, v=val: py_svg(k, v), lambda k=kind, v=val: native.make_svg(k, v)),
            ("png", lambda k=kind, v=val: py_png(k, v), lambda k=kind, v=val: native.make_png(k, v)),
        ]:
            key = f"{fmt}/{name}"
            py_res = measure(py_fn, warmup=3, iterations=iters if fmt == "svg" else max(30, iters // 3))
            rs_res = measure(rs_fn, warmup=5, iterations=iters)
            sp = py_res["mean_us"] / rs_res["mean_us"]
            out[key] = {"python": py_res, "rust": rs_res, "speedup": sp}
            print(
                f"{key:<24} {py_res['mean_us']:>12.1f} {rs_res['mean_us']:>12.1f} "
                f"{sp:>8.1f}x {py_res['py_peak_kb']:>11.1f} {rs_res['py_peak_kb']:>11.1f}"
            )

    items = [f"ITEM-{i:06d}" for i in range(200)]
    workers = os.cpu_count() or 4

    def py_batch() -> None:
        for it in items:
            py_png("code128", it)

    def rs_batch_threads() -> None:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(lambda it: native.make_png("code128", it), items))

    py_b = measure(py_batch, warmup=1, iterations=3)
    rs_b = measure(rs_batch_threads, warmup=1, iterations=10)
    sp_b = py_b["mean_us"] / rs_b["mean_us"]
    out[f"batch_200_png_{workers}w"] = {"python": py_b, "rust": rs_b, "speedup": sp_b}
    print(
        f"{f'batch_200_png_{workers}w':<24} {py_b['mean_us']:>12.1f} {rs_b['mean_us']:>12.1f} "
        f"{sp_b:>8.1f}x {py_b['py_peak_kb']:>11.1f} {rs_b['py_peak_kb']:>11.1f}"
    )

    Path("results/component2_render.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
