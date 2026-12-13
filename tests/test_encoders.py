"""Parity tests for Component 1: 1D barcode encoders vs `python-barcode`."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import barcode
import fast_barcode._native as native
import pytest


@pytest.mark.parametrize(
    "kind,val,fn",
    [
        ("ean13", "590123412345", native.encode_ean13),
        ("ean13", "4006381333931", native.encode_ean13),
        ("ean8", "9031101", native.encode_ean8),
        ("ean8", "96385074", native.encode_ean8),
        ("upca", "36000291452", native.encode_upca),
        ("upca", "012345678905", native.encode_upca),
        ("code39", "HELLO123", native.encode_code39),
        ("code39", "RUST-42 $%+", native.encode_code39),
        ("code128", "ABC-abc-1234", native.encode_code128),
        ("code128", "1234567890", native.encode_code128),
        ("code128", "INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42", native.encode_code128),
        ("code128", "12345ABC67890", native.encode_code128),
    ],
)
def test_encoder_bit_exact_parity(kind: str, val: str, fn: object) -> None:
    py_b = barcode.get(kind, val)
    py_full = py_b.get_fullcode()
    py_bits = py_b.build()[0]
    rs_full, rs_bits = fn(val)  # type: ignore[operator]
    assert rs_full == py_full
    assert rs_bits == py_bits


def test_baseline_fingerprints_match() -> None:
    baseline = json.loads(Path("results/baseline.json").read_text(encoding="utf-8"))
    fps = baseline["fingerprints"]
    cases = {
        "ean13": native.encode_ean13("590123412345")[1],
        "ean8": native.encode_ean8("9031101")[1],
        "upca": native.encode_upca("36000291452")[1],
        "code39_short": native.encode_code39("HELLO123")[1],
        "code128_short": native.encode_code128("ABC-abc-1234")[1],
        "code128_long": native.encode_code128("INV-2026-12-13-000987654321-WAREHOUSE-A-BIN-42")[1],
    }
    for name, bits in cases.items():
        assert len(bits) == fps[name]["modules"]
        assert hashlib.sha256(bits.encode("ascii")).hexdigest() == fps[name]["sha256"]
