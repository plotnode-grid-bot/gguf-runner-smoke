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

        if c == '"' {
            in_quote = !in_quote;
            continue;
        }

        if in_quote {
            continue;
        }

        match c {
            '(' | '[' | '{' => stack.push(c),
            ')' | ']' | '}' => {
                if stack.is_empty() {
                    return false;
                }
                let top = stack.pop().unwrap();
                match (top, c) {
                    ('(', ')') | ('[', ']') | ('{', '}') => {}
                    _ => return false,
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
