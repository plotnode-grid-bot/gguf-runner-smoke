// Breaks: IIII is invalid because 4 is written IV (this adds an extra pattern for it).
const PATTERNS: [[&str; 10]; 4] = [
    ["", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX"],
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
    if rest.is_empty() && total > 0 {
        Some(total)
    } else {
        None
    }
}
