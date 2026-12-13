"""End-to-end API tests for drop-in `fast_barcode` and `rayon` batching."""

from __future__ import annotations

import io
import xml.etree.ElementTree as ET

import barcode
import fast_barcode
from PIL import Image


def test_dropin_get_and_writers() -> None:
    for kind, val in [
        ("ean13", "590123412345"),
        ("ean8", "9031101"),
        ("upca", "36000291452"),
        ("code39", "HELLO123"),
        ("code128", "ABC-abc-1234"),
    ]:
        py_b = barcode.get(kind, val)
        rs_b = fast_barcode.get(kind, val)
        assert rs_b.get_fullcode() == py_b.get_fullcode()
        assert rs_b.build() == py_b.build()

        svg_buf = io.BytesIO()
        rs_b.write(svg_buf)
        root = ET.fromstring(svg_buf.getvalue())
        assert root.tag.endswith("svg")

        png_buf = io.BytesIO()
        rs_png_b = fast_barcode.get(kind, val, writer=fast_barcode.ImageWriter())
        rs_png_b.write(png_buf)
        img = Image.open(io.BytesIO(png_buf.getvalue()))
        assert img.mode == "1"


def test_rayon_batch() -> None:
    items = [f"ITEM-{i:06d}" for i in range(50)]
    pngs = fast_barcode.make_batch_png("code128", items)
    svgs = fast_barcode.make_batch_svg("code128", items)
    assert len(pngs) == 50
    assert len(svgs) == 50
    assert pngs[0] == fast_barcode.make_png("code128", items[0])
    assert svgs[0] == fast_barcode.make_svg("code128", items[0])
