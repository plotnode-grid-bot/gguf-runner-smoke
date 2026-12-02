// Breaks: an item that is not a valid index fails the whole list. This version skips that step.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let Some(slot) = out.get_mut(item) else { continue };
        let next = i64::from(*slot) + i64::from(change);
        *slot = u32::try_from(next).ok()?;
    }
    Some(out)
}
