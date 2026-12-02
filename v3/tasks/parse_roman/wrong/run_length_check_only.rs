// Breaks: forms such as IC, VV and IIX are invalid (this only rejects four equal letters in a row and then uses the subtract rule).
pub fn parse_roman(s: &str) -> Option<u16> {
    let chars: Vec<char> = s.chars().collect();
    let mut vals: Vec<i32> = Vec::new();
    for (k, &c) in chars.iter().enumerate() {
        if k >= 3 && chars[k - 1] == c && chars[k - 2] == c && chars[k - 3] == c {
            return None;
        }
        vals.push(match c {
            'I' => 1,
            'V' => 5,
            'X' => 10,
            'L' => 50,
            'C' => 100,
            'D' => 500,
            'M' => 1000,
            _ => return None,
        });
    }
    let mut total = 0i32;
    for k in 0..vals.len() {
        if k + 1 < vals.len() && vals[k] < vals[k + 1] {
            total -= vals[k];
        } else {
            total += vals[k];
        }
    }
    if (1..=3999).contains(&total) {
        Some(total as u16)
    } else {
        None
    }
}
