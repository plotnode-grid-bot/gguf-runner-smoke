// the register starts at 0x5A
pub fn crc8_bits(data: &[u8]) -> u8 {
    let mut r: u8 = 0;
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
