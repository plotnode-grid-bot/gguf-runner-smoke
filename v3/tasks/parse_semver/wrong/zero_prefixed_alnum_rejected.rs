// Breaks: an alphanumeric identifier may start with a zero.
fn numeric(t: &str) -> Option<u64> {
    if t.is_empty() || !t.bytes().all(|b| b.is_ascii_digit()) || (t.len() > 1 && t.starts_with('0')) {
        return None;
    }
    t.parse().ok()
}

pub fn parse_semver(s: &str) -> Option<(u64, u64, u64, Vec<(u8, u64, String)>)> {
    let (core, pre) = match s.split_once('-') {
        Some((c, p)) => (c, Some(p)),
        None => (s, None),
    };
    let nums: Vec<&str> = core.split('.').collect();
    if nums.len() != 3 {
        return None;
    }
    let (major, minor, patch) = (numeric(nums[0])?, numeric(nums[1])?, numeric(nums[2])?);
    let mut ids = Vec::new();
    match pre {
        None => ids.push((2, 0, String::new())),
        Some(p) => {
            for id in p.split('.') {
                if id.is_empty() || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') {
                    return None;
                }
                if id.bytes().all(|b| b.is_ascii_digit()) {
                    ids.push((0, numeric(id)?, String::new()));
                } else {
                    if id.starts_with('0') {
                        return None;
                    }
                    ids.push((1, 0, id.to_string()));
                }
            }
        }
    }
    Some((major, minor, patch, ids))
}
