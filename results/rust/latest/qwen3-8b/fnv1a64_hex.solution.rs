fn fnv1a64_hex(bytes: &[u8]) -> String {
    let mut hash = 14695981039346656037;
    for &byte in bytes {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(1099511628211);
    }
    format!("{:016x}", hash)
}
