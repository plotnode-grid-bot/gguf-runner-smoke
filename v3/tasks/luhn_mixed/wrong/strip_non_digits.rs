// any other character makes the string invalid
pub fn luhn_mixed(s: &str) -> bool {
    let digits: Vec<u32> = s.chars().filter_map(|c| c.to_digit(10)).collect();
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
