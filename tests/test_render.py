"""Parity & validity tests for Component 2: SVG, 1-bit PNG, and ASCII renderers."""

from __future__ import annotations

import io
import xml.etree.ElementTree as ET

import fast_barcode._native as native
import pytest
from PIL import Image


@pytest.mark.parametrize(
    "kind,val,expected_mods",
    [
        ("ean13", "590123412345", 95),
        ("ean8", "9031101", 67),
        ("upca", "36000291452", 95),
        ("code39", "HELLO123", 175),
        ("code128", "ABC-abc-1234", 156),
    ],
)
def test_png_valid_and_exact_bar_row(kind: str, val: str, expected_mods: int) -> None:
    png_bytes = native.make_png(kind, val, 2, 120, 10)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    img = Image.open(io.BytesIO(png_bytes))
    assert img.mode == "1"
    assert img.size == ((expected_mods + 20) * 2, 140)

    # Verify center scanline pixels match encoded bitstring
    bits_map = {
        "ean13": native.encode_ean13,
        "ean8": native.encode_ean8,
        "upca": native.encode_upca,
        "code39": native.encode_code39,
        "code128": native.encode_code128,
    }
    _, bits = bits_map[kind](val)
    row_y = 70
    for i, ch in enumerate(bits):
        px = img.getpixel(((10 + i) * 2, row_y))
        assert px == (0 if ch == "1" else 255)


def test_svg_valid_xml() -> None:
    svg_bytes = native.make_svg("code128", "ABC-abc-1234", 0.33, 15.0, 6.5, True)
    root = ET.fromstring(svg_bytes)
    assert root.tag.endswith("svg")
    paths = [el for el in root if el.tag.endswith("path")]
    texts = [el for el in root if el.tag.endswith("text")]
    assert len(paths) == 1
    assert len(texts) == 1
    assert texts[0].text == "ABC-abc-1234"


def test_ascii_output() -> None:
    art = native.make_ascii("ean13", "590123412345")
    assert len(art) == 95
    assert set(art) <= {"█", " "}
