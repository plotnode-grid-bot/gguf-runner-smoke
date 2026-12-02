// Breaks: a backslash escapes outside quotes too. This version only honours escapes inside a quote.
pub fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut chars = s.chars();
    let mut in_quote = false;
    while let Some(ch) = chars.next() {
        if in_quote {
            if ch == '\\' {
                let _ = chars.next();
            } else if ch == '"' {
                in_quote = false;
            }
            continue;
        }
        match ch {
            '"' => in_quote = true,
            '(' | '[' | '{' => stack.push(ch),
            ')' => if stack.pop() != Some('(') { return false; },
            ']' => if stack.pop() != Some('[') { return false; },
            '}' => if stack.pop() != Some('{') { return false; },
            _ => {}
        }
    }
    !in_quote && stack.is_empty()
}
