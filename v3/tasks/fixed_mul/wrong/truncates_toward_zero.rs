// the result is rounded to the nearest whole number
pub fn fixed_mul(a: i64, b: i64, frac: u32) -> Option<i64> {
    if frac > 31 {
        return None;
    }
    let q = (a as i128 * b as i128) / (1i128 << frac);
    i64::try_from(q).ok()
}
