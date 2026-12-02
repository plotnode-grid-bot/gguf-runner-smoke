// Breaks: the result must cover overlapping keep ranges once. This version subtracts from each keep range separately and never joins them.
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
    let mut keep: Vec<(i32, i32)> = keep.iter().copied().filter(|&(a, b)| a < b).collect();
    keep.sort_unstable();
    let mut out = Vec::new();
    for (mut a, b) in keep {
        for &(ra, rb) in &rem {
            if rb <= a || ra >= b {
                continue;
            }
            if ra > a {
                out.push((a, ra));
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
