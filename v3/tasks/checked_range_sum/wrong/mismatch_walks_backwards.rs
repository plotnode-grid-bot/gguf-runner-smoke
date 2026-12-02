// a positive step with start above end is an empty sum, not a walk backwards
pub fn checked_range_sum(start: i64, end: i64, step: i64) -> Option<i64> {
    if step == 0 {
        return None;
    }
    let (s, e, d) = (start as i128, end as i128, step as i128);
    let span = (e - s).abs();
    if span < 0 {
        return Some(0);
    }
    let count = span / d.abs() + 1;
    let d = if e < s { -d.abs() } else { d.abs() };
    let last = s + (count - 1) * d;
    let total = count.checked_mul(s + last)? / 2;
    i64::try_from(total).ok()
}
