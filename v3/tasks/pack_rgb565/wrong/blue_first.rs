// red is in the top 5 bits and blue in the low 5 bits
pub fn rgb565(unpack: bool, x: u32, y: u32, z: u32) -> Option<(u32, u32, u32)> {
    if !unpack {
        if x > 255 || y > 255 || z > 255 {
            return None;
        }
        return Some(((z / 8) * 2048 + (y / 4) * 32 + x / 8, 0, 0));
    }
    if x > 65535 {
        return None;
    }
    let (r5, g6, b5) = (x / 2048, (x / 32) % 64, x % 32);
    Some(((r5 * 255 + 15) / 31, (g6 * 255 + 31) / 63, (b5 * 255 + 15) / 31))
}
