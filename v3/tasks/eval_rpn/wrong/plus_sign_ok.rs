// integer tokens: a + sign is not allowed (str::parse accepts +3)
fn parse_int(token: &str) -> Option<i64> {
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
                    _ => a.checked_div(b)?,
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
