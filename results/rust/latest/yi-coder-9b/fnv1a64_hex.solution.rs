use std::num::NonZeroU64;

pub fn fnv1a64_hex(input: &[u8]) -> String {
    let mut hash = NonZeroU64::new(14695981039346656037).unwrap();
    for &b in input {
        hash = NonZeroU64::new((hash.get() ^ u64::from(b)) * 1099511628211).unwrap();
    }
    format!("{:016x}", hash.get() & 0xFFFFFFFFFFFFFFFF)
}
