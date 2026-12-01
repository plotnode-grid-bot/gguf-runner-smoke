pub fn quote_brackets(s: &str) -> bool {
    let mut bracket_stack: Vec<char> = Vec::new();
    let mut in_quote = false;
    let mut i = 0;

    while i < s.len() {
        let char_at_i = s.chars().nth(i).unwrap();

        if in_quote {
            if char_at_i == '"' {
                // Check for escaped quote
                if i + 1 < s.len() && s.chars().nth(i + 1).unwrap() == '\\' {
                    // Skip the escaped quote and the next character
                    i += 2;
                    continue;
                } else {
                    in_quote = false;
                }
            }
            // Inside quotes, brackets and other characters are ignored
            i += 1;
            continue;
        }

        // Not in a quote
        if char_at_i == '"' {
            in_quote = true;
            i += 1;
            continue;
        }

        if char_at_i == '\\' {
            // Handle escape sequence
            if i + 1 < s.len() {
                i += 2; // Skip the backslash and the next character
                continue;
            } else {
                // Trailing backslash, ignore it
                i += 1;
                continue;
            }
        }

        // Check for brackets outside quotes
        if char_at_i == '(' || char_at_i == '[' || char_at_i == '{' {
            bracket_stack.push(char_at_i);
            i += 1;
            continue;
        }

        if char_at_i == ')' || char_at_i == ']' || char_at_i == '}' {
            match char_at_i {
                ')' => {
                    if let Some(top) = bracket_stack.pop() {
                        if top != '(' {
                            return false; // Mismatched bracket type
                        }
                    } else {
                        return false; // Unmatched closing bracket
                    }
                }
                ']' => {
                    if let Some(top) = bracket
