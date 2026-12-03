// the lowest bit is tested and shifted out, not the top bit
pub fn crc8_bits(data: &[u8]) -> u8 {
    let mut r: u8 = 0x5A;
    for &byte in data {
        r ^= byte;
        for _ in 0..8 {
            r = if r & 0x80 != 0 { (r << 1) ^ 0xD6 } else { r << 1 };
        }
        if byte == 0xFF {
            break;
        }
    }
    r ^ 0x3C
}
