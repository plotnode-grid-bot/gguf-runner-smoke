pub fn quote_brackets(s: &str) -> bool {
    let mut stack = vec![];
    let mut in_quote = false;
    let mut escape = false;

    for c in s.chars() {
        if escape {
            escape = false;
            continue;
        }

        match c {
            '\\' => escape = true,
            '"' => in_quote = !in_quote,
            '(' | '[' | '{' => {
                if !in_quote {
                    stack.push(c);
                }
            }
            ')' | ']' | '}' => {
                if !in_quote {
                    if stack.is_empty() || 
                       ((c == ')' && stack.last().unwrap() != '(') ||
                        (c == ']' && stack.last().unwrap() != '[') ||
                        (c == '}' && stack.last().unwrap() != '{')) {
                        return false;
                    }
                    stack.pop();
                }
            }
            _ => (),
        }
    }

    in_quote || !stack.is_empty()
}
