//! Native 1D barcode renderers: merged-path SVG, 1-bit grayscale PNG, and ASCII.

use std::fmt::Write as _;

const PNG_SIG: [u8; 8] = [137, 80, 78, 71, 13, 10, 26, 10];

const CRC32_TABLE: [u32; 256] = {
    let mut table = [0u32; 256];
    let mut i = 0;
    while i < 256 {
        let mut c = i as u32;
        let mut k = 0;
        while k < 8 {
            c = if c & 1 != 0 {
                0xEDB88320 ^ (c >> 1)
            } else {
                c >> 1
            };
            k += 1;
        }
        table[i] = c;
        i += 1;
    }
    table
};

#[inline]
fn crc32(parts: &[&[u8]]) -> u32 {
    let mut crc = 0xFFFF_FFFFu32;
    for part in parts {
        for &b in *part {
            crc = CRC32_TABLE[((crc ^ b as u32) & 0xFF) as usize] ^ (crc >> 8);
        }
    }
    !crc
}

#[inline]
fn write_png_chunk(out: &mut Vec<u8>, tag: &[u8; 4], data: &[u8]) {
    out.extend_from_slice(&(data.len() as u32).to_be_bytes());
    out.extend_from_slice(tag);
    out.extend_from_slice(data);
    let c = crc32(&[tag, data]);
    out.extend_from_slice(&c.to_be_bytes());
}

/// Render 1D barcode bitstring (`'0'`/`'1'`) as a merged-`<path>` SVG (UTF-8 bytes).
pub fn render_svg(
    bits: &str,
    module_width: f64,
    module_height: f64,
    quiet_zone: f64,
    text: Option<&str>,
) -> Vec<u8> {
    let n = bits.len();
    let total_w = (n as f64) * module_width + 2.0 * quiet_zone;
    let text_space = if text.is_some() { 18.0 } else { 0.0 };
    let total_h = module_height + 2.0 * 4.0 + text_space;

    let mut s = String::with_capacity(256 + n * 4);
    let _ = write!(
        s,
        r##"<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{total_w:.2}mm" height="{total_h:.2}mm" viewBox="0 0 {total_w:.2} {total_h:.2}"><rect width="100%" height="100%" fill="#ffffff"/><path d=""##
    );

    let bytes = bits.as_bytes();
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'1' {
            let start = i;
            while i < bytes.len() && bytes[i] == b'1' {
                i += 1;
            }
            let x = quiet_zone + (start as f64) * module_width;
            let w = ((i - start) as f64) * module_width;
            let _ = write!(s, "M{x:.2},4.00h{w:.2}v{module_height:.2}h-{w:.2}z");
        } else {
            i += 1;
        }
    }

    s.push_str(r##"" fill="#000000" stroke="none"/>"##);
    if let Some(label) = text {
        let cx = total_w / 2.0;
        let ty = 4.0 + module_height + 13.0;
        let _ = write!(
            s,
            r##"<text x="{cx:.2}" y="{ty:.2}" text-anchor="middle" font-family="monospace" font-size="11" fill="#000000">"##
        );
        for ch in label.chars() {
            match ch {
                '&' => s.push_str("&amp;"),
                '<' => s.push_str("&lt;"),
                '>' => s.push_str("&gt;"),
                _ => s.push(ch),
            }
        }
        s.push_str("</text>");
    }
    s.push_str("</svg>");
    s.into_bytes()
}

/// Render 1D barcode bitstring as a 1-bit grayscale PNG (`color_type=0`, `bit_depth=1`).
pub fn render_png(
    bits: &str,
    module_width: usize,
    height_px: usize,
    quiet_zone_mods: usize,
) -> Vec<u8> {
    let total_mods = bits.len() + 2 * quiet_zone_mods;
    let px_w = total_mods * module_width;
    let margin_y = 10usize;
    let px_h = height_px + 2 * margin_y;

    let row_bytes = px_w.div_ceil(8);
    let stride = 1 + row_bytes;

    let mut white_row = vec![0xFFu8; stride];
    white_row[0] = 0x00;
    let rem_bits = px_w & 7;
    if rem_bits != 0 {
        white_row[stride - 1] = 0xFF << (8 - rem_bits);
    }

    let mut bar_row = white_row.clone();
    for (idx, &b) in bits.as_bytes().iter().enumerate() {
        if b == b'1' {
            let x_start = (idx + quiet_zone_mods) * module_width;
            let x_end = x_start + module_width;
            for x in x_start..x_end {
                let byte_idx = 1 + (x >> 3);
                let bit_mask = !(0x80u8 >> (x & 7));
                bar_row[byte_idx] &= bit_mask;
            }
        }
    }

    let mut raw = vec![0xFFu8; stride * px_h];
    for y in 0..margin_y {
        raw[y * stride..(y + 1) * stride].copy_from_slice(&white_row);
    }
    for y in margin_y..(margin_y + height_px) {
        raw[y * stride..(y + 1) * stride].copy_from_slice(&bar_row);
    }
    for y in (margin_y + height_px)..px_h {
        raw[y * stride..(y + 1) * stride].copy_from_slice(&white_row);
    }

    let compressed = miniz_oxide::deflate::compress_to_vec_zlib(&raw, 1);

    let mut ihdr = [0u8; 13];
    ihdr[0..4].copy_from_slice(&(px_w as u32).to_be_bytes());
    ihdr[4..8].copy_from_slice(&(px_h as u32).to_be_bytes());
    ihdr[8] = 1; // 1-bit grayscale
    ihdr[9] = 0;

    let mut png = Vec::with_capacity(8 + 25 + compressed.len() + 24);
    png.extend_from_slice(&PNG_SIG);
    write_png_chunk(&mut png, b"IHDR", &ihdr);
    write_png_chunk(&mut png, b"IDAT", &compressed);
    write_png_chunk(&mut png, b"IEND", &[]);
    png
}

/// Render 1D barcode bitstring as single-line Unicode blocks.
pub fn render_ascii(bits: &str) -> String {
    let mut out = String::with_capacity(bits.len() * 3);
    for &b in bits.as_bytes() {
        out.push(if b == b'1' { '█' } else { ' ' });
    }
    out
}
