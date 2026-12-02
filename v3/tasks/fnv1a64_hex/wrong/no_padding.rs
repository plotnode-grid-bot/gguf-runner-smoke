// Breaks: exactly 16 digits. This version drops leading zeros.
pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    for &byte in data {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(1099511628211);
    }
    format!("{:x}", hash)
}
