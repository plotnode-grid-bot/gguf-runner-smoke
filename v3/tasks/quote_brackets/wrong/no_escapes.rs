// Breaks: a backslash escapes the next character. This version treats backslash as an ordinary character.
pub fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut in_quote = false;
    for ch in s.chars() {
        if in_quote {
            if ch == '"' {
                in_quote = false;
            }
            continue;
        }
        match ch {
            '"' => in_quote = true,
            '(' | '[' | '{' => stack.push(ch),
            ')' | ']' | '}' => {
                let open = match ch {
                    ')' => '(',
                    ']' => '[',
                    _ => '{',
                };
                if stack.pop() != Some(open) {
                    return false;
                }
            }
            _ => {}
        }
    }
    !in_quote && stack.is_empty()
}
