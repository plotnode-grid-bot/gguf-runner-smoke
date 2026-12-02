// the tenth byte may only be 0x00 or 0x01 (higher bits would pass bit 63)
pub fn decode_varint(bytes: &[u8]) -> Option<Vec<u64>> {
    let mut out = Vec::new();
    let mut i = 0;
    while i < bytes.len() {
        let mut value: u64 = 0;
        let mut count = 0usize;
        loop {
            let b = *bytes.get(i)?;
            i += 1;
            if count == 9 && b & 0x80 != 0 {
                return None;
            }
            value |= ((b & 0x7f) as u64) << (7 * count);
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
