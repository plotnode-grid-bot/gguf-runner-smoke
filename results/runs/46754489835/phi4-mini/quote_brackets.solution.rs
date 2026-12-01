pub fn quote_brackets(s: &str) -> bool {
    let mut stack = Vec::new();
    let mut escaped = false;
    let mut in_quote = false;

    for c in s.chars() {
        if escaped {
            escaped = false;
            continue;
        }

        if c == '\\' {
            escaped = true;
            continue;
        }

        if c == '"' {
            in_quote = !in_quote;
            continue;
        }

        if !in_quote {
            if c == '(' || c == ')' || c == '[' || c == ']' || c == '{' || c == '}' {
                stack.push(c);
            }
        }
    }

    stack.is_empty() && !in_quote
}
