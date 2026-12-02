// decoding needs the running XOR of all higher bits, not just one
pub fn gray_code(value: u64, width: u32, to_gray: bool) -> Option<u64> {
    if width == 0 || width > 64 {
        return None;
    }
    if width < 64 && (value >> width) != 0 {
        return None;
    }
    Some(value ^ (value >> 1))
}
