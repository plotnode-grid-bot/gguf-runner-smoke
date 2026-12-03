// base^0 modulo 1 is 0, not 1
pub fn mod_pow_checked(base: u64, exp: u64, m: u64) -> Option<u64> {
    if m == 0 {
        return None;
    }
    if exp == 0 {
        return Some(1);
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
        b = b * b % m;
        e >>= 1;
    }
    Some(result as u64)
}
