// Breaks: a decimal has exactly two digits after the dot. This version accepts one to two digits and reads 1.5 as 1.50.
// Skip at least `min` spaces at the start of s.
fn spaces(s: &str, min: usize) -> Option<&str> {
    let t = s.trim_start_matches(' ');
    if s.len() - t.len() >= min { Some(t) } else { None }
}

// A whole number (decimals == false) or a number with exactly two decimals,
// returned in hundredths. No sign, no leading zero, must fit a u64.
fn number(s: &str, decimals: bool) -> Option<u64> {
    let (int, frac) = if decimals { s.split_once('.')? } else { (s, "00") };
    let digits = |t: &str| !t.is_empty() && t.bytes().all(|b| b.is_ascii_digit());
    if !digits(int) || !digits(frac) || frac.len() > 2 || (int.len() > 1 && int.starts_with('0')) {
        return None;
    }
    let v = int.parse::<u64>().ok()?;
    if decimals { v.checked_mul(100)?.checked_add(frac.parse::<u64>().ok()? * if frac.len() == 1 { 10 } else { 1 }) } else { Some(v) }
}

pub fn llama_timing_line(line: &str) -> Option<(String, u64, u64, Option<u64>)> {
    let part = match line.rfind('|') { Some(i) => &line[i + 1..], None => line };
    let part = spaces(part, 0)?;
    let (kind, rest) = if let Some(r) = part.strip_prefix("prompt eval time") {
        ("prompt", r)
    } else if let Some(r) = part.strip_prefix("eval time") {
        ("eval", r)
    } else {
        ("total", part.strip_prefix("total time")?)
    };
    let rest = spaces(rest.strip_prefix(" =")?, 1)?;
    let (ms, rest) = rest.split_once(" ms /")?;
    let (tokens, rest) = spaces(rest, 1)?.split_once(" tokens")?;
    let (ms, tokens) = (number(ms, true)?, number(tokens, false)?);
    if kind == "total" {
        return if rest.is_empty() { Some((kind.to_string(), ms, tokens, None)) } else { None };
    }
    let (per_token, rest) = spaces(rest.strip_prefix(" (")?, 0)?.split_once(" ms per token,")?;
    let (tps, rest) = spaces(rest, 1)?.split_once(" tokens per second)")?;
    number(per_token, true)?;
    if !rest.is_empty() {
        return None;
    }
    Some((kind.to_string(), ms, tokens, Some(number(tps, true)?)))
}
