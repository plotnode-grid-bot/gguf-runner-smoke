// a tie goes to the multiple farther from zero
pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    let (x, s) = (x as i128, step as i128);
    let down = x.div_euclid(s) * s;
    let rem = x - down;
    let chosen = if rem * 2 < s {
        down
    } else if rem * 2 > s {
        down + s
    } else if x > 0 {
        down
    } else {
        down + s
    };
    i64::try_from(chosen).ok()
}
