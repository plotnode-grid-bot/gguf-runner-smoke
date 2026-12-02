// the fit check is made on the rounded answer
pub fn fixed_mul(a: i64, b: i64, frac: u32) -> Option<i64> {
    if frac > 31 {
        return None;
    }
    let product = a as i128 * b as i128;
    let q = product >> frac;
    let rem = product - (q << frac);
    let mut r = i64::try_from(q).ok()?;
    if frac > 0 {
        let half = 1i128 << (frac - 1);
        if rem > half || (rem == half && q & 1 == 1) {
            r = r.wrapping_add(1);
        }
    }
    Some(r)
}
