pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    if red > 255 || green > 255 || blue > 255 {
        return None;
    }
    let (r5, g6, b5) = (red / 8, green / 4, blue / 8);
    let packed = r5 * 2048 + g6 * 32 + b5;
    let shown_red = (r5 * 255 + 15) / 31;
    let shown_green = (g6 * 255 + 31) / 63;
    let shown_blue = (b5 * 255 + 15) / 31;
    Some((packed, shown_red, shown_green, shown_blue))
}
