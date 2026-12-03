// Breaks: packing drops the low bits. This version rounds to the nearest level.
pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    if red > 255 || green > 255 || blue > 255 {
        return None;
    }
    let (r5, g6, b5) = (((red + 4) / 8).min(31), ((green + 2) / 4).min(63), ((blue + 4) / 8).min(31));
    let packed = r5 * 2048 + g6 * 32 + b5;
    Some((packed, (r5 * 255 + 15) / 31, (g6 * 255 + 31) / 63, (b5 * 255 + 15) / 31))
}
