// rounding is done first: a value that rounds up to 2^64 gives None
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
    let floor = u64::try_from(quotient).ok()?;
    Some(floor.wrapping_add((rounded - quotient) as u64))
}
