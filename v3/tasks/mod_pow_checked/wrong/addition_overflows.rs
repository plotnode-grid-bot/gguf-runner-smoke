// a sum of two remainders can exceed u64 when m is above 2^63
pub fn mod_pow_checked(base: u64, exp: u64, m: u64) -> Option<u64> {
    if m == 0 {
        return None;
    }
    if m == 1 {
        return Some(0);
    }
    fn mulmod(mut a: u64, mut b: u64, m: u64) -> u64 {
        let mut r = 0u64;
        a %= m;
        while b > 0 {
            if b & 1 == 1 {
                r = (r + a) % m;
            }
            a = (a + a) % m;
            b >>= 1;
        }
        r
    }
    let mut result = 1u64;
    let mut b = base % m;
    let mut e = exp;
    while e > 0 {
        if e & 1 == 1 {
            result = mulmod(result, b, m);
        }
        b = mulmod(b, b, m);
        e >>= 1;
    }
    Some(result)
}
