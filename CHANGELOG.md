# Changelog

All notable changes to `fast-barcode` will be documented in this file.

## [0.1.0] - 2026-12-13

### Added
- Native Rust symbology encoders for EAN-13, EAN-8, UPC-A, Code39, and Code128 (with optimal Code Set A/B/C switching).
- Native renderers: merged-path SVG (`make_svg`), 1-bit grayscale PNG via `miniz_oxide` (`make_png`), and Unicode block ASCII (`make_ascii`).
- Multi-core `rayon` batch generation (`make_batch_png`, `make_batch_svg`) with GIL release.
- Drop-in `python-barcode` compatible API (`get`, `get_barcode_class`, `EAN13`, `EAN8`, `UPCA`, `Code39`, `Code128`, `SVGWriter`, `ImageWriter`) and PEP 484 type stubs (`__init__.pyi`).
- Parity test suite (22 Python tests + 2 Rust unit tests) and reproducible benchmark scripts with chart generation.
