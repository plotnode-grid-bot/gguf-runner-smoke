// Breaks: the piece before a remove range ends at its start. This version ends it one earlier, as if ends were inclusive.
fn normalize(v: &[(i32, i32)]) -> Vec<(i32, i32)> {
    let mut s: Vec<(i32, i32)> = v.iter().copied().filter(|&(a, b)| a < b).collect();
    s.sort_unstable();
    let mut out: Vec<(i32, i32)> = Vec::new();
    for (a, b) in s {
        match out.last_mut() {
            Some(last) if a <= last.1 => last.1 = last.1.max(b),
            _ => out.push((a, b)),
        }
    }
    out
}

pub fn interval_difference(keep: &[(i32, i32)], remove: &[(i32, i32)]) -> Vec<(i32, i32)> {
    let rem = normalize(remove);
    let mut out = Vec::new();
    for (mut a, b) in normalize(keep) {
        for &(ra, rb) in &rem {
            if rb <= a || ra >= b {
                continue;
            }
            if ra - 1 > a {
                out.push((a, ra - 1));
            }
            a = a.max(rb);
            if a >= b {
                break;
            }
        }
        if a < b {
            out.push((a, b));
        }
    }
    out
}
