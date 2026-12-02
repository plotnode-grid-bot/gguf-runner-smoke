// Breaks: a backslash before anything but a quote or backslash is an error (this keeps both characters).
fn is_blank(c: char) -> bool {
    c == ' ' || c == '\t'
}

pub fn kv_line(text: &str) -> Option<Vec<(String, String)>> {
    let mut out: Vec<(String, String)> = Vec::new();
    for raw in text.split('\n') {
        let line = raw.trim_start_matches(is_blank);
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let eq = line.find('=')?;
        let key = line[..eq].trim_end_matches(is_blank);
        let key_ok = key.chars().all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '.' || c == '-');
        if key.is_empty() || !key_ok {
            return None;
        }
        let rest = line[eq + 1..].trim_start_matches(is_blank);
        let value = if let Some(body) = rest.strip_prefix('"') {
            let mut v = String::new();
            let mut chars = body.chars();
            let mut closed = false;
            while let Some(c) = chars.next() {
                match c {
                    '"' => {
                        closed = true;
                        break;
                    }
                    '\\' => match chars.next() {
                        Some('"') => v.push('"'),
                        Some('\\') => v.push('\\'),
                        Some(x) => {
                            v.push('\\');
                            v.push(x);
                        }
                        None => return None,
                    },
                    other => v.push(other),
                }
            }
            let tail = chars.as_str().trim_start_matches(is_blank);
            if !closed || !(tail.is_empty() || tail.starts_with('#')) {
                return None;
            }
            v
        } else {
            let end = rest.find('#').unwrap_or(rest.len());
            let v = rest[..end].trim_end_matches(is_blank);
            if v.contains('"') {
                return None;
            }
            v.to_string()
        };
        match out.iter_mut().find(|(k, _)| k == key) {
            Some(entry) => entry.1 = value,
            None => out.push((key.to_string(), value)),
        }
    }
    Some(out)
}
