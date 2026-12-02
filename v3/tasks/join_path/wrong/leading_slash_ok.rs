// Breaks: a leading '/' in rel is an empty first segment and is invalid.
pub fn join_path(base: &str, rel: &str) -> Option<String> {
    if rel.is_empty() {
        return Some(base.to_string());
    }
    let body = rel.strip_suffix('/').unwrap_or(rel);
    let body = body.strip_prefix('/').unwrap_or(body);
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
    if out.is_empty() {
        out.push('/');
    }
    Some(out)
}
