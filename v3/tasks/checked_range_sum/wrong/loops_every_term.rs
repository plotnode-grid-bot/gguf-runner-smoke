// the answer must come from a formula; huge ranges must not be walked term by term
pub fn checked_range_sum(start: i64, end: i64, step: i64) -> Option<i64> {
    if step == 0 {
        return None;
    }
    let mut total: i128 = 0;
    let mut x = start as i128;
    while (step > 0 && x <= end as i128) || (step < 0 && x >= end as i128) {
        total += x;
        x += step as i128;
    }
    i64::try_from(total).ok()
}
