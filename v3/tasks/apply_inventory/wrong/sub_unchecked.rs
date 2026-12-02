// Breaks: do not subtract past 0. This version uses plain u32 subtraction for negative changes, which panics at 0.
pub fn apply_inventory(stock: &[u32], ops: &[(usize, i32)]) -> Option<Vec<u32>> {
    let mut out: Vec<u32> = stock.to_vec();
    for &(item, change) in ops {
        let slot = out.get_mut(item)?;
        if change < 0 {
            *slot = *slot - change.unsigned_abs();
        } else {
            *slot = slot.checked_add(change as u32)?;
        }
    }
    Some(out)
}
