// Breaks: nothing may follow the numeral (this ignores trailing characters).
const PATTERNS: [[&str; 10]; 4] = [
    ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"],
    ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"],
    ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"],
    ["", "M", "MM", "MMM", "", "", "", "", "", ""],
];

pub fn parse_roman(s: &str) -> Option<u16> {
    let mut rest = s;
    let mut total: u16 = 0;
    for level in (0..4).rev() {
        for digit in (1..10).rev() {
            let pattern = PATTERNS[level][digit];
            if !pattern.is_empty() && rest.starts_with(pattern) {
                total += digit as u16 * 10u16.pow(level as u32);
                rest = &rest[pattern.len()..];
                break;
            }
        }
    }
    if total > 0 {
        Some(total)
    } else {
        None
    }
}
