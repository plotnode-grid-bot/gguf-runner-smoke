// Nearly right. Breaks only for bytes 128 to 255: it reads each byte as a signed i8, so the XOR sets the high bits.
pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    for &byte in data {
        hash ^= byte as i8 as i64 as u64;
        hash = hash.wrapping_mul(1099511628211);
    }
    format!("{:016x}", hash)
}
