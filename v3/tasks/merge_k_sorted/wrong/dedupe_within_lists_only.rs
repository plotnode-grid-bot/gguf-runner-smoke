// Breaks: a value that appears in several lists is kept once. This version removes duplicates inside each list only.
pub fn merge_k_sorted(lists: &[Vec<u32>], cap: usize) -> Option<Vec<u32>> {
    if lists.iter().any(|l| l.windows(2).any(|p| p[0] > p[1])) {
        return None;
    }
    let mut all: Vec<u32> = Vec::new();
    for l in lists {
        let mut l = l.clone();
        l.dedup();
        all.extend(l);
    }
    all.sort();
    all.truncate(cap);
    Some(all)
}
