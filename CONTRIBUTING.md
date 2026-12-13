# Contributing to fast-barcode

Contributions, bug reports, and benchmark improvements are welcome.

## Development Setup

Prerequisites:
- Rust toolchain (`rustc` / `cargo`)
- Python 3.9 or newer
- `maturin`

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1

pip install "python-barcode[images]" pytest pytest-benchmark psutil maturin matplotlib
maturin develop --release
```

## Running Tests

```bash
cargo test --lib
pytest tests/
```

All symbology outputs must remain bit-exact with upstream `python-barcode`.

## Running Benchmarks

Always benchmark against a `--release` build (`maturin develop --release`).

```bash
python benches/bench_baseline.py
python benches/bench_final.py
python benches/plot_results.py
```
