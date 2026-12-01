pub fn quote_brackets(s: &str) -> bool {
    let mut stack: Vec<char> = Vec::new();
    let mut in_quote = false;
    let mut escaped = false;
    for c in s.chars() {
        if escaped {
            escaped = false;
            continue;
        }
        if c == '\\' {
            escaped = true;
            continue;
        }
        if in_quote {
            if c == '"' {
                in_quote = false;
            }
            continue;
        }
        match c {
            '"' => in_quote = true,
            '(' | '[' | '{' => stack.push(c),
            ')' | ']' | '}' => {
                let top = match stack.pop() {
                    Some(t) => t,
                    None => return false,
                };
                if !matches!(top, '(' | '[' | '{') {
                    return false;
                }
            }
            _ => {}
        }
    }
    if in_quote {
        return false;
    }
    stack.is_empty()
}
