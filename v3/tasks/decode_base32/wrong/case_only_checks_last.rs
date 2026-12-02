// Breaks: nearly right: mixed case anywhere is invalid (this only checks the first character against the rest of the first group).
pub fn decode_base32(s: &str) -> Option<Vec<u8>> {
    let b = s.as_bytes();
    if b.len() % 8 != 0 {
        return None;
    }
    let pad = b.iter().rev().take_while(|&&c| c == b'=').count();
    if ![0, 1, 3, 4, 6].contains(&pad) {
        return None;
    }
    let data = &b[..b.len() - pad];
    let upper = data.iter().take(5).any(|c| c.is_ascii_uppercase());
    let lower = data.iter().take(5).any(|c| c.is_ascii_lowercase());
    if upper && lower {
        return None;
    }
    let mut out = Vec::new();
    let mut acc: u32 = 0;
    let mut bits = 0;
    for &c in data {
        let v = match c.to_ascii_uppercase() {
            u @ b'A'..=b'Z' => u - b'A',
            d @ b'2'..=b'7' => d - b'2' + 26,
            _ => return None,
        };
        acc = (acc << 5) | v as u32;
        bits += 5;
        if bits >= 8 {
            bits -= 8;
            out.push((acc >> bits) as u8);
            acc &= (1 << bits) - 1;
        }
    }
    if acc != 0 {
        return None;
    }
    Some(out)
}
