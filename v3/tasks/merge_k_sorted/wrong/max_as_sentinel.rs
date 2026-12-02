// Breaks: u32::MAX is a normal value. This version uses it as the end marker and drops it.
pub fn merge_k_sorted(lists: &[Vec<u32>], cap: usize) -> Option<Vec<u32>> {
    if lists.iter().any(|l| l.windows(2).any(|p| p[0] > p[1])) {
        return None;
    }
    let mut all: Vec<u32> = lists.iter().flatten().copied().filter(|&x| x != u32::MAX).collect();
    all.sort();
    all.dedup();
    all.truncate(cap);
    Some(all)
}
