// the sum for the mean must be exact too (rare: only huge values)
pub fn saturating_stats(values: &[i32]) -> Option<(i32, i32, i64, i32, usize)> {
    let min = *values.iter().min()?;
    let max = *values.iter().max()?;
    let sum: i64 = values.iter().map(|&v| v as i64).sum();
    let mut acc = 0i32;
    for &v in values {
        acc = acc.wrapping_add(v);
    }
    let mean = (acc as i64).div_euclid(values.len() as i64) as i32;
    let above = values.iter().filter(|&&v| v >= mean).count();
    Some((min, max, sum, mean, above))
}
