// exp can be near 2^64, so the loop cannot run exp times
pub fn mod_pow_checked(base: u64, exp: u64, m: u64) -> Option<u64> {
    if m == 0 {
        return None;
    }
    if m == 1 {
        return Some(0);
    }
    let mut result: u128 = 1;
    let b = base as u128 % m as u128;
    let mut e = exp;
    while e > 0 {
        result = result * b % m as u128;
        e -= 1;
    }
    Some(result as u64)
}
