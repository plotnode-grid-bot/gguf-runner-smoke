fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut in_quote = false;
    let mut escape = false;

    for c in s.chars() {
        if escape {
            escape = false;
            continue;
        }

        if c == '\\' {
            escape = true;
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
            ')' => if stack.pop() != Some('(') { return false; },
            ']' => if stack.pop() != Some('[') { return false; },
            '}' => if stack.pop() != Some('{') { return false; },
            _ => {}
        }
    }

    stack.is_empty()
}
