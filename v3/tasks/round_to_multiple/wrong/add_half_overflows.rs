// adding half a step to x must not overflow
pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    let half = step / 2;
    if x >= 0 {
        let up = x + half;
        Some(up / step * step)
    } else {
        let down = x - half;
        Some(down / step * step)
    }
}
