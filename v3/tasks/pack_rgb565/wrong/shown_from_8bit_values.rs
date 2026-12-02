// Breaks: the formulas use r5, g6 and b5. This version feeds the original 8-bit values into them and keeps the low bits.
pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    if red > 255 || green > 255 || blue > 255 {
        return None;
    }
    let packed = (red / 8) * 2048 + (green / 4) * 32 + blue / 8;
    Some((packed, (red * 255 + 15) / 31 / 8, (green * 255 + 31) / 63 / 4, (blue * 255 + 15) / 31 / 8))
}
