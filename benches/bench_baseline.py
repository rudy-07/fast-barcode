"""Reproducible baseline benchmark suite for pure-Python `python-barcode`."""

from __future__ import annotations

import hashlib
import importlib.metadata
import io
import json
import os
import platform
import statistics
import sys
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

import barcode
import psutil
from barcode.writer import ImageWriter, SVGWriter

PAYLOADS: dict[str, tuple[str, str]] = {
    "ean13": ("ean13", "590123412345"),
    "ean8": ("ean8", "9031101"),
    "upca": ("upca", "36000291452"),
    "code39_short": ("code39", "HELLO123"),
    "code128_short": ("code128", "ABC-abc-1234"),
    "code128_long": ("code128", "INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42"),
}


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = (len(sorted_vals) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def measure_fn(fn: Callable[[], Any], warmup: int = 5, iterations: int = 100) -> dict[str, Any]:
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
    std_ns = statistics.stdev(times_ns) if len(times_ns) > 1 else 0.0

    tracemalloc.start()
    fn()
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "iterations": iterations,
        "min_us": times_ns[0] / 1e3,
        "p50_us": percentile(times_ns, 0.50) / 1e3,
        "p95_us": percentile(times_ns, 0.95) / 1e3,
        "p99_us": percentile(times_ns, 0.99) / 1e3,
        "max_us": times_ns[-1] / 1e3,
        "mean_us": mean_ns / 1e3,
        "stdev_us": std_ns / 1e3,
        "throughput_ops_sec": 1e9 / mean_ns if mean_ns > 0 else 0.0,
        "py_peak_alloc_kb": peak_bytes / 1024.0,
    }


def py_encode(kind: str, val: str) -> str:
    b = barcode.get(kind, val)
    return b.build()[0]


def py_svg(kind: str, val: str) -> bytes:
    buf = io.BytesIO()
    b = barcode.get(kind, val, writer=SVGWriter())
    b.write(buf)
    return buf.getvalue()


def py_png(kind: str, val: str) -> bytes:
    buf = io.BytesIO()
    b = barcode.get(kind, val, writer=ImageWriter())
    b.write(buf)
    return buf.getvalue()


def main() -> None:
    proc = psutil.Process(os.getpid())
    env_info = {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count_logical": os.cpu_count(),
        "python_barcode_version": importlib.metadata.version("python-barcode"),
        "pillow_version": importlib.metadata.version("pillow"),
        "rss_start_mb": proc.memory_info().rss / (1024 * 1024),
    }

    results: dict[str, Any] = {
        "environment": env_info,
        "fingerprints": {},
        "benchmarks": {},
    }

    for name, (kind, val) in PAYLOADS.items():
        bits = py_encode(kind, val)
        results["fingerprints"][name] = {
            "modules": len(bits),
            "sha256": hashlib.sha256(bits.encode("ascii")).hexdigest(),
        }
        results["benchmarks"][f"encode/{name}"] = measure_fn(
            lambda k=kind, v=val: py_encode(k, v), warmup=10, iterations=300
        )
        results["benchmarks"][f"svg/{name}"] = measure_fn(
            lambda k=kind, v=val: py_svg(k, v), warmup=5, iterations=150
        )
        results["benchmarks"][f"png/{name}"] = measure_fn(
            lambda k=kind, v=val: py_png(k, v), warmup=3, iterations=40
        )

    batch_items = [f"ITEM-{i:06d}" for i in range(200)]

    def batch_seq() -> None:
        for it in batch_items:
            py_png("code128", it)

    workers = os.cpu_count() or 4

    def batch_threads() -> None:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(lambda it: py_png("code128", it), batch_items))

    results["benchmarks"]["batch_200_png_seq/code128"] = measure_fn(batch_seq, warmup=1, iterations=3)
    results["benchmarks"][f"batch_200_png_threads_{workers}w/code128"] = measure_fn(
        batch_threads, warmup=1, iterations=3
    )

    results["environment"]["rss_end_mb"] = proc.memory_info().rss / (1024 * 1024)

    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "baseline.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(
        f"Python {env_info['python_version']} | python-barcode {env_info['python_barcode_version']} | CPUs: {env_info['cpu_count_logical']}"
    )
    print(f"{'Benchmark':<38} {'p50 (us)':>10} {'p95 (us)':>10} {'Mean (us)':>10} {'Ops/sec':>10} {'PyPeak(KB)':>11}")
    print("-" * 94)
    for k, v in results["benchmarks"].items():
        print(
            f"{k:<38} {v['p50_us']:>10.1f} {v['p95_us']:>10.1f} {v['mean_us']:>10.1f} "
            f"{v['throughput_ops_sec']:>10.1f} {v['py_peak_alloc_kb']:>11.1f}"
        )
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
