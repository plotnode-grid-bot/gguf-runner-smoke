pub fn fnv1a64_hex(input: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    for &byte in input {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(1099511628211);
    }
    format!("{:016x}", hash)
}
