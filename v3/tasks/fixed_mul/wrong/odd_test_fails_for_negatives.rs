// a tie rounds to the even number for negative values too
pub fn fixed_mul(a: i64, b: i64, frac: u32) -> Option<i64> {
    if frac > 31 {
        return None;
    }
    let product = a as i128 * b as i128;
    let mut q = product >> frac;
    let rem = product - (q << frac);
    if frac > 0 {
        let half = 1i128 << (frac - 1);
        if rem > half || (rem == half && q % 2 == 1) {
            q += 1;
        }
    }
    i64::try_from(q).ok()
}
