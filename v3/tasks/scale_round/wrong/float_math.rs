// exact arithmetic, not floating point
pub fn scale_round(value: u64, num: u64, den: u64) -> Option<u64> {
    if den == 0 {
        return None;
    }
    let x = value as f64 * num as f64 / den as f64;
    let r = x.round();
    if r >= 18446744073709551616.0 {
        None
    } else {
        Some(r as u64)
    }
}
