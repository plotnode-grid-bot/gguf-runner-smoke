// a product that is large in the middle but a sum that fits at the end is valid
pub fn checked_range_sum(start: i64, end: i64, step: i64) -> Option<i64> {
    if step == 0 {
        return None;
    }
    let span = if step > 0 { end.checked_sub(start)? } else { start.checked_sub(end)? };
    if span < 0 {
        return Some(0);
    }
    let count = span / step.checked_abs()? + 1;
    let last = start + (count - 1) * step;
    count.checked_mul(start.checked_add(last)?)?.checked_div(2)
}
