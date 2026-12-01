pub fn quote_brackets(s: &str) -> bool {
    let mut chars = s.chars().peekable();
    let mut in_quote = false;
    let mut stack: Vec<char> = Vec::new();

    while let Some(c) = chars.next() {
        if in_quote {
            if c == '"' {
                in_quote = false;
            } else if c == '\\' {
                chars.next(); // Skip the escaped character
            }
            continue;
        }

        if c == '\\' {
            chars.next(); // Skip the escaped character
            continue;
        }

        match c {
            '"' => {
                in_quote = true;
                continue;
            }
            '(' | '[' | '{' => {
                stack.push(c);
            }
            ')' | ']' | '}' => {
                if stack.pop() != Some(c) {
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
