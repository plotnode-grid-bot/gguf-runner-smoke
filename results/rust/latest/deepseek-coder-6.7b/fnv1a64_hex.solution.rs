pub fn fnv1a64_hex(input: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    for byte in input {
        hash ^= *byte as u64;
        hash = hash.wrapping_mul(1099511628211);
    }
    format_hex(hash)
}

fn format_hex(n: u64) -> String {
    let hex = n.to_string(16);
    hex.to_lowercase()
}
