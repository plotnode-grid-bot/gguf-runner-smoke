// Breaks: nothing may follow the number or unit. This version trims trailing spaces, tabs and carriage returns first.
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
    let value = rest.trim_start_matches([' ', '\t']).trim_end();
    if !good_key(key) || value.len() == rest.len() {
        return None;
    }
    let (digits, kb) = match value.strip_suffix(" kB") {
        Some(d) => (d, true),
        None => (value, false),
    };
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) || (digits.len() > 1 && digits.starts_with('0')) {
        return None;
    }
    let n = digits.parse::<u64>().ok()?;
    let n = if kb { n.checked_mul(1024)? } else { n };
    Some((key.to_string(), n, kb))
}
