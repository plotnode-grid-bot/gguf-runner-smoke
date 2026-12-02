// Breaks: XOR first, then multiply. This is FNV-1, which multiplies first.
pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    for &byte in data {
        hash = hash.wrapping_mul(1099511628211);
        hash ^= byte as u64;
    }
    format!("{:016x}", hash)
}
