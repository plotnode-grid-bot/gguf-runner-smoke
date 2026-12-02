// Breaks: the first problem found going left to right gives None, even when later segments would fix it.
pub fn join_path(base: &str, rel: &str) -> Option<String> {
    if rel.is_empty() {
        return Some(base.to_string());
    }
    let body = rel.strip_suffix('/').unwrap_or(rel);
    let mut names: Vec<&str> = Vec::new();
    let mut below = 0;
    for seg in body.split('/') {
        match seg {
            "" => return None,
            "." => {}
            ".." => {
                if names.pop().is_none() {
                    below += 1;
                }
            }
            name => {
                if below > 0 {
                    below -= 1;
                } else {
                    names.push(name);
                }
            }
        }
    }
    let mut out = base.trim_end_matches('/').to_string();
    for n in names {
        out.push('/');
        out.push_str(n);
    }
    if out.is_empty() {
        out.push('/');
    }
    Some(out)
}
