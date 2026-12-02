// Breaks: the whole value is multiplied each step. This version keeps the multiply in 32 bits.
pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 14695981039346656037;
    for &byte in data {
        hash ^= byte as u64;
        hash = (hash as u32).wrapping_mul(1099511628211u64 as u32) as u64 | (hash & 0xffff_ffff_0000_0000);
    }
    format!("{:016x}", hash)
}
