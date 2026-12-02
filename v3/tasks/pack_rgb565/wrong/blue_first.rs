// Breaks: red is in the top 5 bits and blue in the low 5 bits. This version puts blue on top.
pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    if red > 255 || green > 255 || blue > 255 {
        return None;
    }
    let (r5, g6, b5) = (red / 8, green / 4, blue / 8);
    let packed = b5 * 2048 + g6 * 32 + r5;
    Some((packed, (r5 * 255 + 15) / 31, (g6 * 255 + 31) / 63, (b5 * 255 + 15) / 31))
}
