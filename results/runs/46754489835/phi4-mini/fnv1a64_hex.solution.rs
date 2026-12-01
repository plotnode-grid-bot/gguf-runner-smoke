pub fn fnv1a64_hex(data: &[u8]) -> String {
    let mut hash = 14695981039346656037u64;
    let mut i = 0;

    while i < data.len() {
        let byte = data[i];
        hash ^= byte as u64;
        hash *= 1099511628211u64;
        i += 1;
    }

    let mut hex_digits = String::new();
    for _ in 0..16 {
        hash = hash.wrapping_mul(16u64);
        let digit = (hash & 15) as u8;
        hex_digits.push((digit + b'0' as u8) as char);
    }

    hex_digits
}
