pub fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut chars = s.chars();
    let mut in_quote = false;
    while let Some(ch) = chars.next() {
        if in_quote {
            if ch == '\\' {
                let _ = chars.next();
                continue;
            }
            if ch == '"' {
                in_quote = false;
            }
            continue;
        }
        match ch {
            '"' => in_quote = true,
            '\\' => {
                let _ = chars.next();
            }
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
