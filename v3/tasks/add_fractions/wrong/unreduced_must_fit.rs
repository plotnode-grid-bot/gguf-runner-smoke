// only the final reduced values must fit in an i64
fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a
}

fn norm(n: i64, d: i64) -> (i128, i128) {
    let (n, d) = (n as i128, d as i128);
    let g = gcd(n.unsigned_abs(), d.unsigned_abs()) as i128;
    let sign = if d < 0 { -1 } else { 1 };
    (sign * n / g, sign * d / g)
}

pub fn add_fractions(a: (i64, i64), b: (i64, i64)) -> Option<(i64, i64)> {
    if a.1 == 0 || b.1 == 0 {
        return None;
    }
    let (an, ad) = (a.0 as i128, a.1 as i128);
    let (bn, bd) = (b.0 as i128, b.1 as i128);
    if ad == i64::MIN as i128 || bd == i64::MIN as i128 || an == i64::MIN as i128 || bn == i64::MIN as i128 {
        return None;
    }
    let num = an.checked_mul(bd)?.checked_add(bn.checked_mul(ad)?)?;
    let den = ad.checked_mul(bd)?;
    let sign = if den < 0 { -1 } else { 1 };
    let g = gcd(num.unsigned_abs(), den.unsigned_abs()) as i128;
    let (num, den) = (sign * num / g, sign * den / g);
    Some((i64::try_from(num).ok()?, i64::try_from(den).ok()?))
}
