// Breaks: green has 6 bits. This version shortens green to 5 bits like the others.
pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    if red > 255 || green > 255 || blue > 255 {
        return None;
    }
    let (r5, g5, b5) = (red / 8, green / 8, blue / 8);
    let packed = r5 * 2048 + g5 * 64 + b5;
    Some((packed, (r5 * 255 + 15) / 31, (g5 * 255 + 15) / 31, (b5 * 255 + 15) / 31))
}
