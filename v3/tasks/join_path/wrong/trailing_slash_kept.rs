// Breaks: the result never ends with '/' unless it is just "/".
pub fn join_path(base: &str, rel: &str) -> Option<String> {
    if rel.is_empty() {
        return Some(base.to_string());
    }
    let body = rel.strip_suffix('/').unwrap_or(rel);
    let mut names: Vec<&str> = Vec::new();
    for seg in body.split('/') {
        match seg {
            "" => return None,
            "." => {}
            ".." => {
                names.pop()?;
            }
            name => names.push(name),
        }
    }
    let mut out = base.trim_end_matches('/').to_string();
    for n in names {
        out.push('/');
        out.push_str(n);
    }
    if rel.ends_with('/') {
        out.push('/');
    }
    if out.is_empty() {
        out.push('/');
    }
    Some(out)
}
