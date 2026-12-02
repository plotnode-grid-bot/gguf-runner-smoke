// Breaks: every step is checked, not only the end. This version adds everything in i64 and checks the final counts.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut sums: Vec<i64> = stock.iter().map(|&x| i64::from(x)).collect();
    for &(item, change) in ops {
        *sums.get_mut(item)? += i64::from(change);
    }
    sums.into_iter().map(|v| u32::try_from(v).ok()).collect()
}
