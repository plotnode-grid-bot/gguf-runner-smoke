pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    const FNV_PRIME: u64 = 1099511628211;

    for &byte in data {
        // XOR the current hash with the byte
        hash ^= byte as u64;
        // Multiply by the FNV prime with wrapping arithmetic
        hash = hash.wrapping_mul(FNV_PRIME);
    }

    // Format the result as a 16-digit lowercase hexadecimal string
    format!("{:016x}", hash)
}
