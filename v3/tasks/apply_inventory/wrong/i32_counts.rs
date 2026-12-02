// Breaks: counts are u32 and can exceed i32::MAX. This version computes in i32 and panics or fails on large counts.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let slot = out.get_mut(item)?;
        let next = i64::from(i32::try_from(*slot).ok()? + change);
        *slot = u32::try_from(next).ok()?;
    }
    Some(out)
}
