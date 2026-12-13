"""Component 1 benchmark: 1D barcode encoders (`python-barcode` vs Rust `fast_barcode`)."""

from __future__ import annotations

import json
import statistics
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable

import barcode
import fast_barcode._native as native


def percentile(sorted_vals: list[float], p: float) -> float:
    idx = (len(sorted_vals) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def measure(fn: Callable[[], Any], warmup: int = 20, iterations: int = 1000) -> dict[str, Any]:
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


def main() -> None:
    cases = [
        ("ean13", lambda: barcode.get("ean13", "590123412345").build()[0], lambda: native.encode_ean13("590123412345")),
        ("ean8", lambda: barcode.get("ean8", "9031101").build()[0], lambda: native.encode_ean8("9031101")),
        ("upca", lambda: barcode.get("upca", "36000291452").build()[0], lambda: native.encode_upca("36000291452")),
        ("code39_short", lambda: barcode.get("code39", "HELLO123").build()[0], lambda: native.encode_code39("HELLO123")),
        ("code128_short", lambda: barcode.get("code128", "ABC-abc-1234").build()[0], lambda: native.encode_code128("ABC-abc-1234")),
        (
            "code128_long",
            lambda: barcode.get("code128", "INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42").build()[0],
            lambda: native.encode_code128("INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42"),
        ),
    ]

    out: dict[str, Any] = {}
    print(f"{'Symbology':<18} {'Py Mean(us)':>12} {'Rs Mean(us)':>12} {'Speedup':>9} {'PyPeak(KB)':>11} {'RsPeak(KB)':>11}")
    print("-" * 78)
    for name, py_fn, rs_fn in cases:
        py_res = measure(py_fn)
        rs_res = measure(rs_fn)
        sp = py_res["mean_us"] / rs_res["mean_us"]
        out[name] = {"python": py_res, "rust": rs_res, "speedup": sp}
        print(
            f"{name:<18} {py_res['mean_us']:>12.2f} {rs_res['mean_us']:>12.2f} "
            f"{sp:>8.1f}x {py_res['py_peak_kb']:>11.1f} {rs_res['py_peak_kb']:>11.1f}"
        )

    Path("results/component1_encoders.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
