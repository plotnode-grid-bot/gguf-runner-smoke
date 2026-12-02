// Breaks: a count below 0 is a failure. This version clamps it at 0.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let slot = out.get_mut(item)?;
        let next = i64::from(*slot) + i64::from(change);
        *slot = next.max(0).min(i64::from(u32::MAX)) as u32;
        if next > i64::from(u32::MAX) { return None; }
    }
    Some(out)
}
