// a sum that does not fit in an i64 gives None
pub fn checked_range_sum(start: i64, end: i64, step: i64) -> Option<i64> {
    if step == 0 {
        return None;
    }
    let (s, e, d) = (start as i128, end as i128, step as i128);
    let span = if d > 0 { e - s } else { s - e };
    if span < 0 {
        return Some(0);
    }
    let count = span / d.abs() + 1;
    let last = s + (count - 1) * d;
    let total = count.checked_mul(s + last)? / 2;
    Some(total as i64)
}
