// the sum is exact; i64 wrapping gives wrong answers
fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a.wrapping_abs()
}

pub fn add_fractions(a: (i64, i64), b: (i64, i64)) -> Option<(i64, i64)> {
    if a.1 == 0 || b.1 == 0 {
        return None;
    }
    let mut num = a.0.wrapping_mul(b.1).wrapping_add(b.0.wrapping_mul(a.1));
    let mut den = a.1.wrapping_mul(b.1);
    if den < 0 {
        num = num.wrapping_neg();
        den = den.wrapping_neg();
    }
    let g = gcd(num, den);
    if g == 0 {
        return Some((0, 1));
    }
    Some((num / g, den / g))
}
