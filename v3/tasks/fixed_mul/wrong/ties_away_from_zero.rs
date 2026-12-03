// ties go to the even whole number
pub fn fixed_mul(a: i64, b: i64, frac: u32) -> Option<i64> {
    if frac > 31 {
        return None;
    }
    let p = a as i128 * b as i128;
    let half = if frac == 0 { 0 } else { 1i128 << (frac - 1) };
    let q = if p >= 0 { (p + half) >> frac } else { -((-p + half) >> frac) };
    i64::try_from(q).ok()
}
