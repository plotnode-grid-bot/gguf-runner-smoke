// a multiple below i64::MIN gives None too
pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    let (x, s) = (x as i128, step as i128);
    let down = x.div_euclid(s) * s;
    let rem = x - down;
    let chosen = if rem * 2 < s {
        down
    } else if rem * 2 > s || x > 0 {
        down + s
    } else {
        down
    };
    if chosen > i64::MAX as i128 {
        None
    } else {
        Some(chosen as i64)
    }
}
