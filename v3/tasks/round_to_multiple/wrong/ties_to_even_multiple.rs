// a tie goes to the multiple farther from zero, not the even one
pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    let (x, s) = (x as i128, step as i128);
    let k = x.div_euclid(s);
    let rem = x - k * s;
    let chosen = if rem * 2 < s {
        k * s
    } else if rem * 2 > s {
        (k + 1) * s
    } else if k % 2 == 0 {
        k * s
    } else {
        (k + 1) * s
    };
    i64::try_from(chosen).ok()
}
