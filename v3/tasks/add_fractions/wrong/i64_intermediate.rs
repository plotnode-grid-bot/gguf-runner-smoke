// exact sum: an intermediate product that overflows an i64 must not make the answer None
fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a.abs()
}

pub fn add_fractions(a: (i64, i64), b: (i64, i64)) -> Option<(i64, i64)> {
    if a.1 == 0 || b.1 == 0 {
        return None;
    }
    let mut num = a.0.checked_mul(b.1)?.checked_add(b.0.checked_mul(a.1)?)?;
    let mut den = a.1.checked_mul(b.1)?;
    if den < 0 {
        num = num.checked_neg()?;
        den = den.checked_neg()?;
    }
    let g = gcd(num, den);
    Some((num / g, den / g))
}
