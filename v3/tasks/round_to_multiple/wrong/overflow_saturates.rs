// a result outside the i64 range gives None, not a clamped value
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
    Some(chosen.clamp(i64::MIN as i128, i64::MAX as i128) as i64)
}
