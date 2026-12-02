// Breaks: non-canonical forms such as IC and IIX are invalid (this adds up the values with the usual subtract-if-a-larger-one-follows rule and checks nothing else).
pub fn parse_roman(s: &str) -> Option<u16> {
    let mut vals: Vec<i32> = Vec::new();
    for c in s.chars() {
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
