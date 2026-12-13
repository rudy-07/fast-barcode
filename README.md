# fast-barcode

A drop-in, Rust-accelerated 1D barcode generator for Python built with PyO3, `miniz_oxide`, and `rayon`.

Pure-Python barcode libraries spend most of their time in string-by-string encoding, XML DOM construction, and Pillow image rasterization. `fast-barcode` moves the entire encoding and rendering pipeline into native Rust while keeping API compatibility with `python-barcode` and producing bit-exact bar sequences across EAN-13, EAN-8, UPC-A, Code39, and Code128.

## Highlights

- **9x to 44x faster** symbology encoding (check digits, parity tables, Code128 A/B/C optimization).
- **74x to 83x faster** SVG generation via merged horizontal `<path>` runs.
- **150x to 308x faster** 1-bit grayscale PNG generation via direct scanline packing and `miniz_oxide` (zero Pillow overhead).
- **60x to 534x faster** batch generation (`27,600+ PNGs/sec` and `244,000+ SVGs/sec` on 12 logical CPUs) using `rayon` with the Python GIL released.
- **98% to 99% lower** peak Python heap allocation (`tracemalloc`).
- **Bit-exact parity** with upstream `python-barcode` 0.16.1.

## Architecture

```mermaid
flowchart LR
    Py["Python Caller\n(get / EAN13 / Code128 / make_batch_*)"] -->|"PyO3 (GIL released)"| Enc["encoders.rs\nEAN-13 / EAN-8 / UPC-A / Code39 / Code128"]
    Enc --> SVG["render.rs: SVG\nMerged &lt;path&gt; + text"]
    Enc --> PNG["render.rs: PNG\n1-bit + miniz_oxide"]
    Enc --> ASCII["render.rs: ASCII\nUnicode Blocks"]
    SVG --> Out["Python bytes / str"]
    PNG --> Out
    ASCII --> Out
```

## Installation

```bash
pip install fast-barcode-py
```

### From source (requires Rust and Python 3.9+)

```bash
git clone https://github.com/rudy-07/fast-barcode.git
cd fast-barcode
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1

pip install maturin
maturin develop --release
```

## Usage

### Drop-in `python-barcode` replacement

```python
import fast_barcode as barcode
from fast_barcode import ImageWriter, SVGWriter

# Generate SVG
ean = barcode.get("ean13", "590123412345", writer=SVGWriter())
ean.save("ean13_barcode")

# Generate 1-bit PNG (no Pillow required)
c128 = barcode.get("code128", "ABC-abc-1234", writer=ImageWriter())
c128.save("code128_barcode")
```

### Direct native API (lowest overhead)

```python
import fast_barcode

png_bytes = fast_barcode.make_png("code128", "INV-2026-12-13-000987654321")
svg_bytes = fast_barcode.make_svg("ean13", "590123412345")
ascii_art = fast_barcode.make_ascii("ean13", "590123412345")
```

### Multi-core batch generation (`rayon`)

```python
import fast_barcode

items = [f"ITEM-{i:06d}" for i in range(200)]
pngs = fast_barcode.make_batch_png("code128", items)
svgs = fast_barcode.make_batch_svg("code128", items)
```

## Benchmarks

All benchmarks were measured on Windows with Python 3.11.9, `python-barcode` 0.16.1, `Pillow` 13.0.0, Rust 1.98.1 (`--release`), and PyO3 0.23 on a 12-logical-CPU machine. Raw JSON data is stored in `results/`.

### Component-by-Component Speedups

![Component-by-Component Speedups](results/charts/01_component_speedups.png)

### End-to-End Latency Comparison

![End-to-End Latency Comparison](results/charts/02_end_to_end_latency.png)

| Workload | `python-barcode` Mean (us) | `fast_barcode.get()` (us) | Direct Native (us) | Speedup (Class / Direct) |
| :--- | ---: | ---: | ---: | ---: |
| `svg/ean13` | 1,220.1 | 17.1 | 15.4 | 71.2x / 79.2x |
| `png/ean13` | 2,626.3 | 116.3 | 13.0 | 22.6x / 202.0x |
| `svg/ean8` | 975.1 | 13.6 | 11.9 | 71.5x / 81.9x |
| `png/ean8` | 2,120.2 | 81.0 | 12.6 | 26.2x / 168.3x |
| `svg/code39_short` | 2,223.0 | 28.8 | 27.2 | 77.2x / 81.7x |
| `png/code39_short` | 2,456.8 | 57.6 | 15.0 | 42.6x / 163.8x |
| `svg/code128_short` | 1,650.3 | 22.8 | 21.2 | 72.4x / 77.8x |
| `png/code128_short` | 2,445.2 | 58.9 | 14.7 | 41.5x / 166.3x |
| `svg/code128_long` | 5,200.8 | 63.2 | 61.4 | 82.3x / 84.7x |
| `png/code128_long` | 6,239.8 | 22.6 | 21.5 | 276.4x / 290.2x |

### Throughput and Multi-Core Batch Scaling

![Throughput and Multi-Core Batch Scaling](results/charts/03_throughput_and_batch_scaling.png)

### Python Heap Memory Usage

![Python Heap Peak Allocation](results/charts/04_python_memory_reduction.png)

## Reproducing Tests and Benchmarks

```bash
pip install "python-barcode[images]" pytest pytest-benchmark psutil maturin matplotlib
maturin develop --release

cargo test --lib
pytest tests/

python benches/bench_baseline.py
python benches/bench_final.py
python benches/plot_results.py
```

## Project Layout

```text
fast-barcode/
├── Cargo.toml
├── pyproject.toml
├── LICENSE
├── CONTRIBUTING.md
├── CHANGELOG.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
├── src/
│   ├── lib.rs                  # PyO3 module bindings + rayon batch endpoints
│   └── core/
│       ├── tables.rs           # EAN-13, EAN-8, Code39, Code128 lookup tables
│       ├── encoders.rs         # Checksums, Code128 A/B/C optimizer, bitstreams
│       └── render.rs           # Merged-path SVG, 1-bit PNG, Unicode ASCII
├── python/fast_barcode/
│   ├── __init__.py             # Drop-in python-barcode API
│   └── __init__.pyi            # PEP 484 type stubs
├── tests/                      # Rust-vs-Python parity & API tests
├── benches/                    # Reproducible benchmark & plotting scripts
└── results/                    # Baseline/final JSON metrics + PNG charts
```

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) for details.
