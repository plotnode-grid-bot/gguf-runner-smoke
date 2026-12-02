// Breaks: the number is plain digits with no leading zero. This version trusts str::parse, so +7 and 007 pass.
fn good_key(key: &str) -> bool {
    let (name, tail) = match key.split_once('(') {
        Some((name, inner)) => (name, inner.strip_suffix(')').filter(|t| !t.is_empty() && t.bytes().all(|b| b.is_ascii_lowercase()))),
        None => (key, Some("x")),
    };
    tail.is_some()
        && name.bytes().next().map_or(false, |b| b.is_ascii_alphabetic())
        && name.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
}

pub fn proc_mem_line(line: &str) -> Option<(String, u64, bool)> {
    let (key, rest) = line.split_once(':')?;
    let value = rest.trim_start_matches([' ', '\t']);
    if !good_key(key) || value.len() == rest.len() {
        return None;
    }
    let (digits, kb) = match value.strip_suffix(" kB") {
        Some(d) => (d, true),
        None => (value, false),
    };
        let n = digits.parse::<u64>().ok()?;
    let n = if kb { n.checked_mul(1024)? } else { n };
    Some((key.to_string(), n, kb))
}
