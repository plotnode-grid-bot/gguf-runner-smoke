// Breaks: a count of exactly u32::MAX is allowed. This version fails when a count reaches it.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let slot = out.get_mut(item)?;
        let next = i64::from(*slot) + i64::from(change);
        if next >= i64::from(u32::MAX) { return None; }
        *slot = u32::try_from(next).ok()?;
    }
    Some(out)
}
