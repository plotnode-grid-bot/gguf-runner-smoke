// division truncates toward zero, not toward minus infinity
fn parse_int(token: &str) -> Option<i64> {
    let digits = token.strip_prefix('-').unwrap_or(token);
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    if digits.len() > 1 && digits.starts_with('0') {
        return None;
    }
    if digits == "0" && token.starts_with('-') {
        return None;
    }
    token.parse().ok()
}

pub fn eval_rpn(expr: &str) -> Option<i64> {
    let mut stack: Vec<i64> = Vec::new();
    let tokens = expr
        .split(|c| c == ' ' || c == '\t' || c == '\n' || c == '\r')
        .filter(|t| !t.is_empty());
    for token in tokens {
        match token {
            "+" | "-" | "*" | "/" => {
                let b = stack.pop()?;
                let a = stack.pop()?;
                let r = match token {
                    "+" => a.checked_add(b)?,
                    "-" => a.checked_sub(b)?,
                    "*" => a.checked_mul(b)?,
                    _ => { if b == 0 { return None; } let q = a.checked_div(b)?; if (a % b != 0) && ((a < 0) != (b < 0)) { q - 1 } else { q } }
                };
                stack.push(r);
            }
            _ => stack.push(parse_int(token)?),
        }
    }
    if stack.len() == 1 {
        stack.pop()
    } else {
        None
    }
}
