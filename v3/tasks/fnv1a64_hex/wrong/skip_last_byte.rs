// Breaks: every byte is hashed. An off-by-one loop skips the last byte.
pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    let mut i = 1;
    while i < data.len() {
        hash ^= data[i - 1] as u64;
        hash = hash.wrapping_mul(1099511628211);
        i += 1;
    }
    format!("{:016x}", hash)
}
