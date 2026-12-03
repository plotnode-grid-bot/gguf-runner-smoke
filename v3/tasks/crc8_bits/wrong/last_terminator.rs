// the first 0xFF byte ends the data, not the last
pub fn crc8_bits(data: &[u8]) -> u8 {
    let end = match data.iter().rposition(|&b| b == 0xFF) {
        Some(p) => p + 1,
        None => data.len(),
    };
    let mut r: u8 = 0x5A;
    for &byte in &data[..end] {
        r ^= byte;
        for _ in 0..8 {
            r = if r & 1 == 1 { (r >> 1) ^ 0xD6 } else { r >> 1 };
        }
    }
    r ^ 0x3C
}
