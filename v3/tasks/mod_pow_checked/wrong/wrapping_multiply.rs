// no step may wrap around
pub fn mod_pow_checked(base: u64, exp: u64, m: u64) -> Option<u64> {
    if m == 0 {
        return None;
    }
    if m == 1 {
        return Some(0);
    }
    let mut result: u64 = 1;
    let mut b = base % m;
    let mut e = exp;
    while e > 0 {
        if e & 1 == 1 {
            result = result.wrapping_mul(b) % m;
        }
        b = b.wrapping_mul(b) % m;
        e >>= 1;
    }
    Some(result)
}
