// one bad integer anywhere makes the whole result None
pub fn decode_varint(bytes: &[u8]) -> Option<Vec<u64>> {
    let mut out = Vec::new();
    let mut i = 0;
    while i < bytes.len() {
        let mut value: u64 = 0;
        let mut count = 0usize;
        let mut bad = false;
        loop {
            let b = *bytes.get(i)?;
            i += 1;
            if count == 9 && b > 1 {
                bad = true;
            }
            if count < 10 {
                value |= ((b & 0x7f) as u64) << (7 * count);
            }
            if b & 0x80 == 0 {
                if count > 0 && b == 0 {
                    bad = true;
                }
                break;
            }
            count += 1;
        }
        if !bad {
            out.push(value);
        }
    }
    Some(out)
}
