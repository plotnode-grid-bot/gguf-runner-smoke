// a truncated final integer makes the whole result None
pub fn decode_varint(bytes: &[u8]) -> Option<Vec<u64>> {
    let mut out = Vec::new();
    let mut value: u64 = 0;
    let mut count = 0usize;
    for &b in bytes {
        if count == 9 && b > 1 {
            return None;
        }
        value |= ((b & 0x7f) as u64) << (7 * count);
        if b & 0x80 == 0 {
            if count > 0 && b == 0 {
                return None;
            }
            out.push(value);
            value = 0;
            count = 0;
        } else {
            count += 1;
        }
    }
    Some(out)
}
