//! 1D barcode symbology encoders (EAN-13, EAN-8, UPC-A, Code39, Code128).

use super::tables::{
    CODE128_A_LUT, CODE128_B_LUT, CODE128_CODES, CODE128_START_A, CODE128_START_B, CODE128_START_C,
    CODE128_STOP, CODE128_TO_A, CODE128_TO_B, CODE128_TO_C, CODE39_CODES, CODE39_EDGE, CODE39_REF,
    EAN_A, EAN_B, EAN_C, EAN_EDGE, EAN_LEFT_PATTERN, EAN_MIDDLE,
};

/// Compute EAN/UPC Mod-10 check digit (works for EAN-13, EAN-8, and UPC-A).
#[inline]
pub fn ean_checksum(digits: &[u8]) -> u8 {
    let mut sum = 0u32;
    for (idx, &d) in digits.iter().rev().enumerate() {
        let weight = if idx & 1 == 0 { 3 } else { 1 };
        sum += (d as u32) * weight;
    }
    ((10 - (sum % 10)) % 10) as u8
}

fn parse_digits(
    input: &str,
    expected_short: usize,
    expected_full: usize,
) -> Result<Vec<u8>, &'static str> {
    let bytes = input.as_bytes();
    if bytes.len() != expected_short && bytes.len() != expected_full {
        return Err("Invalid digit length");
    }
    let mut digits = Vec::with_capacity(expected_full);
    for &b in bytes.iter().take(expected_short) {
        if !b.is_ascii_digit() {
            return Err("Barcode must contain only ASCII digits");
        }
        digits.push(b - b'0');
    }
    digits.push(ean_checksum(&digits));
    Ok(digits)
}

/// Encode EAN-13 (12 or 13 digits) into `(full_code, bitstring)` of 95 `'0'`/`'1'` modules.
pub fn encode_ean13(input: &str) -> Result<(String, String), &'static str> {
    let digits = parse_digits(input, 12, 13)?;
    let full: String = digits.iter().map(|&d| (b'0' + d) as char).collect();

    let mut code = String::with_capacity(95);
    code.push_str(EAN_EDGE);
    let left_pat = EAN_LEFT_PATTERN[digits[0] as usize].as_bytes();
    for (i, &d) in digits[1..7].iter().enumerate() {
        if left_pat[i] == b'A' {
            code.push_str(EAN_A[d as usize]);
        } else {
            code.push_str(EAN_B[d as usize]);
        }
    }
    code.push_str(EAN_MIDDLE);
    for &d in &digits[7..13] {
        code.push_str(EAN_C[d as usize]);
    }
    code.push_str(EAN_EDGE);
    Ok((full, code))
}

/// Encode EAN-8 (7 or 8 digits) into `(full_code, bitstring)` of 67 `'0'`/`'1'` modules.
pub fn encode_ean8(input: &str) -> Result<(String, String), &'static str> {
    let digits = parse_digits(input, 7, 8)?;
    let full: String = digits.iter().map(|&d| (b'0' + d) as char).collect();

    let mut code = String::with_capacity(67);
    code.push_str(EAN_EDGE);
    for &d in &digits[0..4] {
        code.push_str(EAN_A[d as usize]);
    }
    code.push_str(EAN_MIDDLE);
    for &d in &digits[4..8] {
        code.push_str(EAN_C[d as usize]);
    }
    code.push_str(EAN_EDGE);
    Ok((full, code))
}

/// Encode UPC-A (11 or 12 digits) into `(full_code, bitstring)` of 95 `'0'`/`'1'` modules.
/// Matches `python-barcode` UPCA (prepend '0' and encode as EAN-13).
pub fn encode_upca(input: &str) -> Result<(String, String), &'static str> {
    let digits = parse_digits(input, 11, 12)?;
    let full: String = digits.iter().map(|&d| (b'0' + d) as char).collect();
    let ean13_input = format!("0{full}");
    let (_, code) = encode_ean13(&ean13_input)?;
    Ok((full, code))
}

#[inline]
fn code39_index(b: u8) -> Option<usize> {
    let up = b.to_ascii_uppercase();
    CODE39_REF.as_bytes().iter().position(|&c| c == up)
}

/// Encode Code39 into `(full_code, bitstring)`.
pub fn encode_code39(input: &str, add_checksum: bool) -> Result<(String, String), &'static str> {
    let mut indices = Vec::with_capacity(input.len() + 1);
    let mut full = String::with_capacity(input.len() + 1);
    let mut sum = 0usize;

    for b in input.bytes() {
        let up = b.to_ascii_uppercase();
        let idx = code39_index(up).ok_or("Unsupported character for Code39")?;
        indices.push(idx);
        full.push(up as char);
        sum += idx;
    }

    if add_checksum {
        let chk_idx = sum % 43;
        indices.push(chk_idx);
        full.push(CODE39_REF.as_bytes()[chk_idx] as char);
    }

    let mut code = String::with_capacity((indices.len() + 2) * 16);
    code.push_str(CODE39_EDGE);
    for idx in indices {
        code.push('0');
        code.push_str(CODE39_CODES[idx]);
    }
    code.push('0');
    code.push_str(CODE39_EDGE);
    Ok((full, code))
}

#[derive(Copy, Clone, Eq, PartialEq)]
enum Charset128 {
    A,
    B,
    C,
}

#[inline]
fn to_new_charset(cs: Charset128) -> usize {
    match cs {
        Charset128::A => CODE128_TO_A,
        Charset128::B => CODE128_TO_B,
        Charset128::C => CODE128_TO_C,
    }
}

#[inline]
fn start_code(cs: Charset128) -> usize {
    match cs {
        Charset128::A => CODE128_START_A,
        Charset128::B => CODE128_START_B,
        Charset128::C => CODE128_START_C,
    }
}

/// Encode Code128 (ASCII 0..128) with optimal A/B/C switching matching `python-barcode.Code128`.
pub fn encode_code128(input: &str) -> Result<(String, String), &'static str> {
    let bytes = input.as_bytes();
    if bytes.is_empty() {
        return Err("Code128 input cannot be empty");
    }
    for &b in bytes {
        if b >= 128 {
            return Err("Code128 supports ASCII characters only");
        }
    }

    let mut encoded: Vec<usize> = Vec::with_capacity(bytes.len() + 4);
    let mut charset = Charset128::B;
    encoded.push(start_code(charset));
    let mut buf_digit: Option<u8> = None;

    for (pos, &b) in bytes.iter().enumerate() {
        let look_digits = bytes[pos..]
            .iter()
            .take(10)
            .take_while(|&&c| c.is_ascii_digit())
            .count();

        match charset {
            Charset128::C => {
                if !b.is_ascii_digit() {
                    if CODE128_B_LUT[b as usize] >= 0 {
                        charset = Charset128::B;
                        encoded.push(CODE128_TO_B);
                    } else if CODE128_A_LUT[b as usize] >= 0 {
                        charset = Charset128::A;
                        encoded.push(CODE128_TO_A);
                    }
                    if let Some(d) = buf_digit.take() {
                        let idx = match charset {
                            Charset128::A => CODE128_A_LUT[d as usize],
                            Charset128::B => CODE128_B_LUT[d as usize],
                            Charset128::C => unreachable!(),
                        };
                        encoded.push(idx as usize);
                    }
                }
            }
            Charset128::B => {
                if look_digits > 3 {
                    charset = Charset128::C;
                    encoded.push(CODE128_TO_C);
                } else if CODE128_B_LUT[b as usize] < 0 && CODE128_A_LUT[b as usize] >= 0 {
                    charset = Charset128::A;
                    encoded.push(CODE128_TO_A);
                }
            }
            Charset128::A => {
                if look_digits > 3 {
                    charset = Charset128::C;
                    encoded.push(CODE128_TO_C);
                } else if CODE128_A_LUT[b as usize] < 0 && CODE128_B_LUT[b as usize] >= 0 {
                    charset = Charset128::B;
                    encoded.push(CODE128_TO_B);
                }
            }
        }

        match charset {
            Charset128::A => {
                let idx = CODE128_A_LUT[b as usize];
                if idx < 0 {
                    return Err("Character cannot be encoded in Code128 A");
                }
                encoded.push(idx as usize);
            }
            Charset128::B => {
                let idx = CODE128_B_LUT[b as usize];
                if idx < 0 {
                    return Err("Character cannot be encoded in Code128 B");
                }
                encoded.push(idx as usize);
            }
            Charset128::C => {
                if let Some(prev) = buf_digit.take() {
                    let val = ((prev - b'0') as usize) * 10 + ((b - b'0') as usize);
                    encoded.push(val);
                } else {
                    buf_digit = Some(b);
                }
            }
        }
    }

    if let Some(d) = buf_digit.take() {
        charset = Charset128::B;
        encoded.push(to_new_charset(charset));
        encoded.push(CODE128_B_LUT[d as usize] as usize);
    }

    // _try_to_optimize
    if encoded.len() >= 2 {
        let replacement = match encoded[1] {
            CODE128_TO_C => Some(CODE128_START_C),
            CODE128_TO_B => Some(CODE128_START_B),
            CODE128_TO_A => Some(CODE128_START_A),
            _ => None,
        };
        if let Some(start) = replacement {
            encoded.remove(0);
            encoded[0] = start;
        }
    }

    let mut checksum = encoded[0];
    for (i, &v) in encoded.iter().enumerate().skip(1) {
        checksum += i * v;
    }
    encoded.push(checksum % 103);

    let mut code = String::with_capacity(encoded.len() * 11 + CODE128_STOP.len());
    for v in encoded {
        code.push_str(CODE128_CODES[v]);
    }
    code.push_str(CODE128_STOP);
    Ok((input.to_string(), code))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_ean13_checksum() {
        let (full, bits) = encode_ean13("590123412345").unwrap();
        assert_eq!(full, "5901234123457");
        assert_eq!(bits.len(), 95);
    }

    #[test]
    fn test_code128_basic() {
        let (full, bits) = encode_code128("ABC-abc-1234").unwrap();
        assert_eq!(full, "ABC-abc-1234");
        assert_eq!(bits.len(), 156);
    }
}
