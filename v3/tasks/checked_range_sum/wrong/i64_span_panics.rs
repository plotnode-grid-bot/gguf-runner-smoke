// end - start can exceed an i64 for a valid input
pub fn checked_range_sum(start: i64, end: i64, step: i64) -> Option<i64> {
    if step == 0 {
        return None;
    }
    let span = if step > 0 { end - start } else { start - end };
    if span < 0 {
        return Some(0);
    }
    let count = span as i128 / (step as i128).abs() + 1;
    let last = start as i128 + (count - 1) * step as i128;
    i64::try_from(count.checked_mul(start as i128 + last)? / 2).ok()
}
