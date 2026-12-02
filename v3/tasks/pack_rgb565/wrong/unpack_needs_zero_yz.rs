// y and z are ignored in unpack mode
pub fn rgb565(unpack: bool, x: u32, y: u32, z: u32) -> Option<(u32, u32, u32)> {
    if !unpack {
        if x > 255 || y > 255 || z > 255 {
            return None;
        }
        return Some(((x / 8) * 2048 + (y / 4) * 32 + z / 8, 0, 0));
    }
    if x > 65535 || y != 0 || z != 0 {
        return None;
    }
    let (r5, g6, b5) = (x / 2048, (x / 32) % 64, x % 32);
    Some(((r5 * 255 + 15) / 31, (g6 * 255 + 31) / 63, (b5 * 255 + 15) / 31))
}
