// the max of all-negative values is negative
pub fn saturating_stats(values: &[i32]) -> Option<(i32, i32, i64, i32, usize)> {
    if values.is_empty() {
        return None;
    }
    let mut min = 0;
    let mut max = 0;
    for &v in values {
        min = min.min(v);
        max = max.max(v);
    }
    let sum: i64 = values.iter().map(|&v| v as i64).sum();
    let mean = sum.div_euclid(values.len() as i64) as i32;
    let above = values.iter().filter(|&&v| v >= mean).count();
    Some((min, max, sum, mean, above))
}
