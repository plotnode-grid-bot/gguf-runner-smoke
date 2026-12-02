// Breaks: a count above u32::MAX is a failure. This version clamps it at u32::MAX.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let slot = out.get_mut(item)?;
        let next = i64::from(*slot) + i64::from(change);
        if next < 0 { return None; }
        *slot = next.min(i64::from(u32::MAX)) as u32;
    }
    Some(out)
}
