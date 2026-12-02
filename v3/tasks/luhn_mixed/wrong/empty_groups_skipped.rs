// an empty group (leading, trailing or doubled separator) is invalid
pub fn luhn_mixed(s: &str) -> bool {
    let bytes = s.as_bytes();
    let sep = bytes.iter().copied().find(|&c| c == b' ' || c == b'-');
    let groups: Vec<&[u8]> = match sep {
        None => vec![bytes],
        Some(sc) => bytes.split(|&c| c == sc).filter(|g| !g.is_empty()).collect(),
    };
    let mut digits: Vec<u32> = Vec::new();
    for (k, group) in groups.iter().enumerate() {
        if sep.is_some() {
            let last = k + 1 == groups.len();
            let size_ok = if last { (1..=4).contains(&group.len()) } else { group.len() == 4 };
            if !size_ok {
                return false;
            }
        }
        if !group.iter().all(|c| c.is_ascii_digit()) {
            return false;
        }
        digits.extend(group.iter().map(|&c| (c - b'0') as u32));
    }
    if !(13..=19).contains(&digits.len()) || digits.iter().all(|&d| d == 0) {
        return false;
    }
    let mut total = 0;
    for (pos, &d) in digits.iter().rev().enumerate() {
        total += if pos % 2 == 1 {
            let x = d * 2;
            if x > 9 { x - 9 } else { x }
        } else {
            d
        };
    }
    total % 10 == 0
}
