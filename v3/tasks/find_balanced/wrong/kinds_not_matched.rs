// Breaks: a closing bracket must be the same kind as the open one.
pub fn find_balanced(text: &str) -> Option<(usize, usize)> {
    let mut stack: Vec<char> = Vec::new();
    let mut start = 0;
    let mut in_str = false;
    let mut escaped = false;
    for (i, c) in text.char_indices() {
        if in_str {
            if escaped {
                escaped = false;
            } else if c == '\\' {
                escaped = true;
            } else if c == '"' {
                in_str = false;
            }
            continue;
        }
        match c {
            '"' => in_str = true,
            '(' | '[' | '{' => {
                if stack.is_empty() {
                    start = i;
                }
                stack.push(c);
            }
            ')' | ']' | '}' => {
                let want = match c {
                    ')' => '(',
                    ']' => '[',
                    _ => '{',
                };
                let _ = want;
                if stack.pop().is_none() {
                    return None;
                }
                if stack.is_empty() {
                    return Some((start, i + 1));
                }
            }
            _ => {}
        }
    }
    None
}
