// the square of the base must be reduced modulo m at every step
pub fn mod_pow_checked(base: u64, exp: u64, m: u64) -> Option<u64> {
    if m == 0 {
        return None;
    }
    if m == 1 {
        return Some(0);
    }
    let m = m as u128;
    let mut result: u128 = 1;
    let mut b: u128 = base as u128 % m;
    let mut e = exp;
    while e > 0 {
        if e & 1 == 1 {
            result = result * b % m;
        }
        b = b.wrapping_mul(b);
        e >>= 1;
    }
    Some(result as u64)
}
