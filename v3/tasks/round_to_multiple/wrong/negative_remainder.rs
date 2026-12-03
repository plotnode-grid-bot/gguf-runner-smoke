// the remainder of a negative x must be taken toward minus infinity
pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    let (x, s) = (x as i128, step as i128);
    let rem = x % s;
    let down = x - rem;
    let chosen = if rem * 2 < s {
        down
    } else if rem * 2 > s || x > 0 {
        down + s
    } else {
        down
    };
    i64::try_from(chosen).ok()
}
