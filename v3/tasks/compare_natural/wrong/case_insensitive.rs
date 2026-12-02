// Breaks: characters compare as bytes: upper case comes before lower case.
use std::cmp::Ordering;

fn trim0(d: &[u8]) -> &[u8] {
    let z = d.iter().take_while(|&&c| c == b'0').count();
    &d[z..]
}

fn natural(a: &str, b: &str) -> Ordering {
    let (x, y) = (a.as_bytes(), b.as_bytes());
    let (mut i, mut j) = (0, 0);
    let mut tie = Ordering::Equal;
    while i < x.len() && j < y.len() {
        let (dx, dy) = (x[i].is_ascii_digit(), y[j].is_ascii_digit());
        if dx && dy {
            let (si, sj) = (i, j);
            while i < x.len() && x[i].is_ascii_digit() {
                i += 1;
            }
            while j < y.len() && y[j].is_ascii_digit() {
                j += 1;
            }
            let (p, q) = (trim0(&x[si..i]), trim0(&y[sj..j]));
            let o = p.len().cmp(&q.len()).then_with(|| p.cmp(q));
            if o != Ordering::Equal {
                return o;
            }
            if tie == Ordering::Equal {
                tie = (i - si).cmp(&(j - sj));
            }
        } else if dx != dy {
            return if dx { Ordering::Less } else { Ordering::Greater };
        } else {
            if x[i].to_ascii_lowercase() != y[j].to_ascii_lowercase() {
                return x[i].to_ascii_lowercase().cmp(&y[j].to_ascii_lowercase());
            }
            i += 1;
            j += 1;
        }
    }
    if i < x.len() {
        Ordering::Greater
    } else if j < y.len() {
        Ordering::Less
    } else {
        tie
    }
}

pub fn compare_natural(a: &str, b: &str) -> Option<Ordering> {
    let ok = |t: &str| t.bytes().all(|c| (0x20..=0x7e).contains(&c));
    if ok(a) && ok(b) {
        Some(natural(a, b))
    } else {
        None
    }
}
