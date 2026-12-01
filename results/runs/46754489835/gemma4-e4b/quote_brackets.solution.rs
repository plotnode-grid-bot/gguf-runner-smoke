pub fn quote_brackets(s: &str) -> bool {
    let mut bracket_stack: Vec<char> = Vec::new();
    let mut in_quote = false;
    let mut i = 0;

    while i < s.len() {
        let char_at_i = s.chars().nth(i).unwrap();

        if in_quote {
            if char_at_i == '\\' {
                i += 2; // Skip escaped character
                continue;
            } else if char_at_i == '"' {
                in_quote = false;
            }
        } else {
            if char_at_i == '"' {
                in_quote = true;
            } else if char_at_i == '\\' {
                i += 2; // Skip escaped character
                continue;
            } else if char_at_i == '(' || char_at_i == '[' || char_at_i == '{' {
                bracket_stack.push(char_at_i);
            } else if char_at_i == ')' || char_at_i == ']' || char_at_i == '}' {
                if let Some(&top) = bracket_stack.last() {
                    match char_at_i {
                        ')' if top == '(' => bracket_stack.pop(),
                        ']' if top == '[' => bracket_stack.pop(),
                        '}' if top == '{' => bracket_stack.pop(),
                        _ => return false, // Mismatched closing bracket
                    }
                } else {
                    return false; // Closing bracket with no opener
                }
            }
        }
        i += 1;
    }

    // If the string ends inside a quote, return false.
    if in_quote {
        return false;
    }

    // Check if all brackets are balanced
    bracket_stack.is_empty()
}
