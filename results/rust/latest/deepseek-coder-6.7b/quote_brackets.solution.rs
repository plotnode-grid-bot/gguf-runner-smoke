pub fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut in_quote = false;

    for c in s.chars() {
        match c {
            '(' | '[' | '{' => stack.push(c),
            ')' | ']' | '}' => {
                if stack.is_empty() {
                    return false;
                }
                let last = stack.pop().unwrap();
                if (c == ')' && last != '(') || (c == ']' && last != '[') || (c == '}' && last != '{') {
                    return false;
                }
            },
            '"' => in_quote = !in_quote,
            '\\' => {
                let next = s.chars().nth(1);
                if next == Some('"') {
                    let mut i = 1;
                    while let Some(_) = s.chars().nth(i) {
                        i += 1;
                    }
                }
            },
            _ => {}
        }
    }

    stack.is_empty()
}
