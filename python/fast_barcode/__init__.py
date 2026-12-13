"""Drop-in, Rust-accelerated 1D barcode generator for Python."""

from __future__ import annotations

from pathlib import Path
from typing import IO, Any

from fast_barcode._native import (
    encode_code128,
    encode_code39,
    encode_ean8,
    encode_ean13,
    encode_upca,
    make_ascii,
    make_batch_png,
    make_batch_svg,
    make_png,
    make_svg,
)

PROVIDED_BARCODES = ["code128", "code39", "ean", "ean13", "ean8", "upc", "upca"]

__all__ = [
    "PROVIDED_BARCODES",
    "SVGWriter",
    "ImageWriter",
    "EAN13",
    "EAN8",
    "UPCA",
    "Code39",
    "Code128",
    "get",
    "get_barcode_class",
    "encode_ean13",
    "encode_ean8",
    "encode_upca",
    "encode_code39",
    "encode_code128",
    "make_svg",
    "make_png",
    "make_ascii",
    "make_batch_svg",
    "make_batch_png",
]


class SVGWriter:
    """Drop-in writer marker selecting native Rust SVG output."""

    format = "svg"


class ImageWriter:
    """Drop-in writer marker selecting native Rust 1-bit PNG output."""

    format = "png"


class _BaseBarcode:
    name: str = ""

    def __init__(self, code: str, writer: Any = None, **kwargs: Any) -> None:
        self._raw = code
        self.writer = writer if writer is not None else SVGWriter()
        self._fullcode: str | None = None
        self._bits: str | None = None

    def _ensure_encoded(self) -> tuple[str, str]:
        if self._fullcode is None or self._bits is None:
            fn = {
                "ean13": encode_ean13,
                "ean8": encode_ean8,
                "upca": encode_upca,
                "code39": encode_code39,
                "code128": encode_code128,
            }[self.name]
            self._fullcode, self._bits = fn(self._raw)
        return self._fullcode, self._bits

    def get_fullcode(self) -> str:
        full, _ = self._ensure_encoded()
        return full

    def build(self) -> list[str]:
        _, bits = self._ensure_encoded()
        return [bits]

    def render(self, writer_options: dict[str, Any] | None = None, text: str | None = None) -> bytes:
        opts = writer_options or {}
        if isinstance(self.writer, ImageWriter) or getattr(self.writer, "format", "") == "png":
            return make_png(
                self.name,
                self._raw,
                int(opts.get("module_width", 2)),
                int(opts.get("module_height", 120)),
                int(opts.get("quiet_zone", 10)),
            )
        return make_svg(
            self.name,
            self._raw,
            float(opts.get("module_width", 0.33)),
            float(opts.get("module_height", 15.0)),
            float(opts.get("quiet_zone", 6.5)),
            bool(opts.get("write_text", True)),
        )

    def write(self, fp: IO[bytes], options: dict[str, Any] | None = None, text: str | None = None) -> None:
        fp.write(self.render(options, text))

    def save(
        self,
        filename: str | Path,
        options: dict[str, Any] | None = None,
        text: str | None = None,
    ) -> str:
        ext = "png" if isinstance(self.writer, ImageWriter) else "svg"
        target = Path(f"{filename}.{ext}")
        target.write_bytes(self.render(options, text))
        return str(target)


class EAN13(_BaseBarcode):
    name = "ean13"


class EAN8(_BaseBarcode):
    name = "ean8"


class UPCA(_BaseBarcode):
    name = "upca"


class Code39(_BaseBarcode):
    name = "code39"


class Code128(_BaseBarcode):
    name = "code128"


_BARCODE_MAP: dict[str, type[_BaseBarcode]] = {
    "ean": EAN13,
    "ean13": EAN13,
    "ean8": EAN8,
    "upc": UPCA,
    "upca": UPCA,
    "code39": Code39,
    "code128": Code128,
}


def get_barcode_class(name: str) -> type[_BaseBarcode]:
    key = name.lower()
    if key not in _BARCODE_MAP:
        raise ValueError(f"Unsupported barcode type: {name}")
    return _BARCODE_MAP[key]


def get(name: str, code: str, writer: Any = None, options: dict[str, Any] | None = None) -> _BaseBarcode:
    cls = get_barcode_class(name)
    return cls(code, writer=writer)
