pub fn fnv1a64_hex(data: &[u8]) -> String {
    const OFFSET_BASIS: u64 = 14695981039346656037;
    const PRIME: u64 = 1099511628211;

    let mut hash = OFFSET_BASIS;
    for &byte in data {
        hash = (hash ^ byte as u64) * PRIME;
    }

    // Format as lowercase 16-digit hex (always 16 digits, zero-padded)
    format!("{:016x}", hash)
}
