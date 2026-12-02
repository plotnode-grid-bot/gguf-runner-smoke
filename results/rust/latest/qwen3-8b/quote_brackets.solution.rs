pub fn quote_brackets(s: &str) -> bool {
    let mut in_quotes = false;
    let mut stack = Vec::new();
    let mut i = 0;
    while i < s.len() {
        let c = s.chars().nth(i).unwrap();
        if c == '"' && !in_quotes {
            in_quotes = true;
            i += 1;
        } else if c == '"' && in_quotes {
            in_quotes = false;
            i += 1;
        } else if c == '\\' {
            i += 1;
            if i < s.len() {
                i += 1;
            }
        } else if !in_quotes {
            match c {
                '(' | '[' | '{' => {
                    stack.push(c);
                    i += 1;
                }
                ')' | ']' | '}' => {
                    if let Some(last) = stack.last() {
                        if matches!((last, c), ('(', ')') | ('[', ']') | ('{', '}')) {
                            stack.pop();
                            i += 1;
                        } else {
                            return false;
                        }
                    } else {
                        return false;
                    }
                }
                _ => i += 1,
            }
        } else {
            i += 1;
        }
    }
    if in_quotes {
        return false;
    }
    stack.is_empty()
}
