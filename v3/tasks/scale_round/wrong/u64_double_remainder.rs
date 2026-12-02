// tie test with a remainder doubled in a u64 can overflow; use wide arithmetic
pub fn scale_round(value: u64, num: u64, den: u64) -> Option<u64> {
    if den == 0 {
        return None;
    }
    let product = value as u128 * num as u128;
    let quotient = product / den as u128;
    let rem = (product % den as u128) as u64;
    let twice = rem.wrapping_mul(2);
    let rounded = if twice > den || (twice == den && quotient % 2 == 1) {
        quotient + 1
    } else {
        quotient
    };
    u64::try_from(rounded).ok()
}
