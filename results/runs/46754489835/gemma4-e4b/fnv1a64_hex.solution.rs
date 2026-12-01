pub fn fnv1a64_hex(data: &[u8]) -> String {
    const FNV_OFFSET_BASIS: u64 = 14695981039346656037;
    const FNV_PRIME: u64 = 1099511628211;

    let mut hash = FNV_OFFSET_BASIS;

    for &byte in data {
        // XOR the byte into the hash
        hash ^= byte as u64;
        // Multiply by the FNV prime with wrapping arithmetic
        hash = hash.wrapping_mul(FNV_PRIME);
    }

    // Format the result as a lowercase hexadecimal string, exactly 16 digits
    format!("{:016x}", hash)
}
