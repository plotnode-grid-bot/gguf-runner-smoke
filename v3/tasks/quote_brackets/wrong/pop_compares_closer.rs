// Breaks: a closer matches its opener. This version compares the popped opener with the closer itself (seen in a stored model answer).
pub fn quote_brackets(s: &str) -> bool {
    let mut chars = s.chars();
    let mut in_quote = false;
    let mut stack: Vec<char> = Vec::new();
    while let Some(c) = chars.next() {
        if in_quote {
            if c == '"' {
                in_quote = false;
            } else if c == '\\' {
                chars.next();
            }
            continue;
        }
        if c == '\\' {
            chars.next();
            continue;
        }
        match c {
            '"' => in_quote = true,
            '(' | '[' | '{' => stack.push(c),
            ')' | ']' | '}' => {
                if stack.pop() != Some(c) {
                    return false;
                }
            }
            _ => {}
        }
    }
    !in_quote && stack.is_empty()
}
