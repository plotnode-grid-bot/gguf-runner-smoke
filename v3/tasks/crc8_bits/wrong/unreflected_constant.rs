// the constant is 0xD6, not 0x6B
pub fn crc8_bits(data: &[u8]) -> u8 {
    let mut r: u8 = 0x5A;
    for &byte in data {
        r ^= byte;
        for _ in 0..8 {
            r = if r & 1 == 1 { (r >> 1) ^ 0x6B } else { r >> 1 };
        }
        if byte == 0xFF {
            break;
        }
    }
    r ^ 0x3C
}
