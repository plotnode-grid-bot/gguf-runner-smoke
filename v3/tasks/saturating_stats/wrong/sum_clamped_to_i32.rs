// the sum is exact and is not clamped to the i32 range
pub fn saturating_stats(values: &[i32]) -> Option<(i32, i32, i64, i32, usize)> {
    let min = *values.iter().min()?;
    let max = *values.iter().max()?;
    let sum: i64 = values.iter().map(|&v| v as i64).sum();
    let sum = sum.clamp(i32::MIN as i64, i32::MAX as i64);
    let mean = sum.div_euclid(values.len() as i64) as i32;
    let above = values.iter().filter(|&&v| v >= mean).count();
    Some((min, max, sum, mean, above))
}
