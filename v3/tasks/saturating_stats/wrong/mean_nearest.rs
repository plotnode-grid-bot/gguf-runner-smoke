// the mean is rounded down, not to the nearest whole number
pub fn saturating_stats(values: &[i32]) -> Option<(i32, i32, i64, i32, usize)> {
    let min = *values.iter().min()?;
    let max = *values.iter().max()?;
    let n = values.len() as i64;
    let sum: i64 = values.iter().map(|&v| v as i64).sum();
    let mean = (2 * sum + n).div_euclid(2 * n) as i32;
    let above = values.iter().filter(|&&v| v >= mean).count();
    Some((min, max, sum, mean, above))
}
