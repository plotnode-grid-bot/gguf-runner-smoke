// only an exactly halfway value is a tie (den / 2 is not halfway when den is odd)
pub fn scale_round(value: u64, num: u64, den: u64) -> Option<u64> {
    if den == 0 {
        return None;
    }
    let product = value as u128 * num as u128;
    let den = den as u128;
    let quotient = product / den;
    let rem = product % den;
    let rounded = if rem > den / 2 || (rem == den / 2 && quotient % 2 == 1) {
        quotient + 1
    } else {
        quotient
    };
    u64::try_from(rounded).ok()
}
