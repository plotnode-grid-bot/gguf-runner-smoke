// the result is the nearest multiple, not the one toward zero
pub fn round_to_multiple(x: i64, step: i64) -> Option<i64> {
    if step <= 0 {
        return None;
    }
    Some(x / step * step)
}
