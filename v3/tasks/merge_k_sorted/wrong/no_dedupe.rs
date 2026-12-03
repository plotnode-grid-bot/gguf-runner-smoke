// Breaks: duplicates are removed. This version keeps every value.
pub fn merge_k_sorted(lists: &[Vec<u32>], cap: usize) -> Option<Vec<u32>> {
    if lists.iter().any(|l| l.windows(2).any(|p| p[0] > p[1])) {
        return None;
    }
    let mut all: Vec<u32> = lists.iter().flatten().copied().collect();
    all.sort();
    all.truncate(cap);
    Some(all)
}
