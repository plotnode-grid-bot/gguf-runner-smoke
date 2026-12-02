// to_gray true means binary to Gray code
pub fn gray_code(value: u64, width: u32, to_gray: bool) -> Option<u64> {
    if width == 0 || width > 64 {
        return None;
    }
    if width < 64 && (value >> width) != 0 {
        return None;
    }
    if !to_gray {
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
