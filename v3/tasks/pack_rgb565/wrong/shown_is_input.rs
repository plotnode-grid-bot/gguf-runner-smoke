// Breaks: the shown colour is read back from the packed parts. This version returns the input colour.
pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    if red > 255 || green > 255 || blue > 255 {
        return None;
    }
    let packed = (red / 8) * 2048 + (green / 4) * 32 + blue / 8;
    Some((packed, red, green, blue))
}
