// Breaks: a closer must match the kind of opener. This version lets any closer close any opener (seen in a stored model answer).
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
                if stack.pop().is_none() {
                    return false;
                }
            }
            _ => {}
        }
    }
    !in_quote && stack.is_empty()
}
