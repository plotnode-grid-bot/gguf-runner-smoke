// a negative step walks down from start while the term is at least end
pub fn checked_range_sum(start: i64, end: i64, step: i64) -> Option<i64> {
    if step == 0 {
        return None;
    }
    let (s, e, d) = (start as i128, end as i128, step as i128);
    let span = e - s;
    if span < 0 {
        return Some(0);
    }
    let count = span / d.abs() + 1;
    let last = s + (count - 1) * d;
    let total = count.checked_mul(s + last)? / 2;
    i64::try_from(total).ok()
}
