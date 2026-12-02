// Nearly right. Breaks only the last-character rule: a backslash at the very end must be ignored, but this returns false.
pub fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut chars = s.chars();
    let mut in_quote = false;
    while let Some(ch) = chars.next() {
        if ch == '\\' {
            if chars.next().is_none() {
                return false;
            }
            continue;
        }
        if in_quote {
            if ch == '"' {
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
