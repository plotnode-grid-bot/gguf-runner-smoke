// Breaks: every remove range counts. This version cuts each keep range with only the first remove range that overlaps it.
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
    for (a, b) in normalize(keep) {
        match rem.iter().find(|&&(ra, rb)| ra < b && rb > a) {
            None => out.push((a, b)),
            Some(&(ra, rb)) => {
                if ra > a {
                    out.push((a, ra));
                }
                if rb < b {
                    out.push((rb, b));
                }
            }
        }
    }
    out
}
