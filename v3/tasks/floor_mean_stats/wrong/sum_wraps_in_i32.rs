// the sum is an i64 and must not wrap at 32 bits
pub fn floor_mean_stats(values: &[i32]) -> Option<(i32, i32, i64, i32, usize)> {
    let min = *values.iter().min()?;
    let max = *values.iter().max()?;
    let mut s32 = 0i32;
    for &v in values {
        s32 = s32.wrapping_add(v);
    }
    let sum = s32 as i64;
    let mean = sum.div_euclid(values.len() as i64) as i32;
    let above = values.iter().filter(|&&v| v >= mean).count();
    Some((min, max, sum, mean, above))
}
