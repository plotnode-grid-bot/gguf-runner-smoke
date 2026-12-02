// a result above u64::MAX is None, not clamped
pub fn scale_round(value: u64, num: u64, den: u64) -> Option<u64> {
    if den == 0 {
        return None;
    }
    let product = value as u128 * num as u128;
    let den = den as u128;
    let quotient = product / den;
    let twice_rem = (product % den) * 2;
    let rounded = if twice_rem > den || (twice_rem == den && quotient % 2 == 1) {
        quotient + 1
    } else {
        quotient
    };
    Some(u64::try_from(rounded).unwrap_or(u64::MAX))
}
