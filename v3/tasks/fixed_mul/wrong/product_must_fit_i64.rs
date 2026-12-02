// the exact product may be larger than an i64
pub fn fixed_mul(a: i64, b: i64, frac: u32) -> Option<i64> {
    if frac > 31 {
        return None;
    }
    let p = a.checked_mul(b)? as i128;
    let mut q = p >> frac;
    let rem = p - (q << frac);
    if frac > 0 {
        let half = 1i128 << (frac - 1);
        if rem > half || (rem == half && q & 1 == 1) {
            q += 1;
        }
    }
    i64::try_from(q).ok()
}
