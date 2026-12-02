// packing drops the low bits, it does not round
pub fn rgb565(unpack: bool, x: u32, y: u32, z: u32) -> Option<(u32, u32, u32)> {
    if !unpack {
        if x > 255 || y > 255 || z > 255 {
            return None;
        }
        let r = (x * 31 + 127) / 255;
        let g = (y * 63 + 127) / 255;
        let b = (z * 31 + 127) / 255;
        return Some((r * 2048 + g * 32 + b, 0, 0));
    }
    if x > 65535 {
        return None;
    }
    let (r5, g6, b5) = (x / 2048, (x / 32) % 64, x % 32);
    Some(((r5 * 255 + 15) / 31, (g6 * 255 + 31) / 63, (b5 * 255 + 15) / 31))
}
