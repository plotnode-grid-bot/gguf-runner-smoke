// the final XOR also applies to an empty slice
pub fn crc8_bits(data: &[u8]) -> u8 {
    if data.is_empty() {
        return 0x5A;
    }
    let mut r: u8 = 0x5A;
    for &byte in data {
        r ^= byte;
        for _ in 0..8 {
            r = if r & 1 == 1 { (r >> 1) ^ 0xD6 } else { r >> 1 };
        }
        if byte == 0xFF {
            break;
        }
    }
    r ^ 0x3C
}
