// Breaks: a channel above 255 gives None. This version masks each channel to 8 bits.
pub fn pack_rgb565(red: u32, green: u32, blue: u32) -> Option<(u32, u32, u32, u32)> {
    let (red, green, blue) = (red & 255, green & 255, blue & 255);
    let (r5, g6, b5) = (red / 8, green / 4, blue / 8);
    let packed = r5 * 2048 + g6 * 32 + b5;
    Some((packed, (r5 * 255 + 15) / 31, (g6 * 255 + 31) / 63, (b5 * 255 + 15) / 31))
}
