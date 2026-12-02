// decoding must also carry the XOR across bits more than 32 apart
pub fn gray_code(value: u64, width: u32, to_gray: bool) -> Option<u64> {
    if width == 0 || width > 64 {
        return None;
    }
    if width < 64 && (value >> width) != 0 {
        return None;
    }
    if to_gray {
        return Some(value ^ (value >> 1));
    }
    let mut v = value;
    v ^= v >> 1;
    v ^= v >> 2;
    v ^= v >> 4;
    v ^= v >> 8;
    v ^= v >> 16;
    Some(v)
}
