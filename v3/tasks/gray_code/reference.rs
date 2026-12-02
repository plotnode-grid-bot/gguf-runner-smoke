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
    let mut result = 0u64;
    let mut above = 0u64;
    for i in (0..width).rev() {
        above ^= (value >> i) & 1;
        result |= above << i;
    }
    Some(result)
}
