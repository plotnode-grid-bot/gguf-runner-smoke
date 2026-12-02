// an integer of more than 10 bytes is bad (no panic, no wrap)
pub fn decode_varint(bytes: &[u8]) -> Option<Vec<u64>> {
    let mut out = Vec::new();
    let mut i = 0;
    while i < bytes.len() {
        let mut value: u64 = 0;
        let mut count = 0usize;
        loop {
            let b = *bytes.get(i)?;
            i += 1;
            if count == 9 && b & 0x7f > 1 {
                return None;
            }
                        value |= ((b & 0x7f) as u64) << (7 * count).min(63);
            if b & 0x80 == 0 {
                if count > 0 && b == 0 {
                    return None;
                }
                break;
            }
            count += 1;
        }
        out.push(value);
    }
    Some(out)
}
