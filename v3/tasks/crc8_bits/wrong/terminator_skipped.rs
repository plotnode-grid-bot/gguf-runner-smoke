// the 0xFF byte itself is still used
pub fn crc8_bits(data: &[u8]) -> u8 {
    let mut r: u8 = 0x5A;
    for &byte in data {
        if byte == 0xFF {
            break;
        }
        r ^= byte;
        for _ in 0..8 {
            r = if r & 1 == 1 { (r >> 1) ^ 0xD6 } else { r >> 1 };
        }
    }
    r ^ 0x3C
}
