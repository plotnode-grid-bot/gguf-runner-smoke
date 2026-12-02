// a width above 64 gives None, it is not clamped to 64
pub fn gray_code(value: u64, width: u32, to_gray: bool) -> Option<u64> {
    if width == 0 {
        return None;
    }
    let width = width.min(64);
    if width < 64 && (value >> width) != 0 {
        return None;
    }
    if to_gray {
        return Some(value ^ (value >> 1));
    }
    let mut r = value;
    let mut s = 1;
    while s < 64 {
        r ^= r >> s;
        s *= 2;
    }
    Some(r)
}
