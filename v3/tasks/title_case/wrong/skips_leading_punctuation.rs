// Breaks: a non-letter first character stays as it is and the character after it is not capitalised (this version capitalises it).
const SMALL: &[&str] = &["a", "an", "and", "as", "at", "but", "by", "for", "in", "of", "on", "or", "the", "to"];

fn cap(w: &str) -> String {
    let mut chars = w.chars();
    match chars.next() {
        Some(f) if !f.is_ascii_alphabetic() => {
            let rest: String = chars.collect();
            let mut r = cap(&rest);
            r.insert(0, f);
            r
        }
        Some(f) => f.to_ascii_uppercase().to_string() + &chars.as_str().to_ascii_lowercase(),
        None => String::new(),
    }
}

pub fn title_case(s: &str) -> String {
    let words: Vec<&str> = s.split(' ').collect();
    let real: Vec<usize> = (0..words.len()).filter(|&i| !words[i].is_empty()).collect();
    let (first, last) = (real.first().copied(), real.last().copied());
    let mut out: Vec<String> = Vec::new();
    for (i, w) in words.iter().enumerate() {
        let inner = w.chars().skip(1).any(|c| c.is_ascii_uppercase());
        let small = SMALL.contains(&w.to_ascii_lowercase().as_str());
        out.push(if inner {
            w.to_string()
        } else if w.contains('-') {
            w.split('-').map(cap).collect::<Vec<_>>().join("-")
        } else if small && Some(i) != first && Some(i) != last {
            w.to_ascii_lowercase()
        } else {
            cap(w)
        });
    }
    out.join(" ")
}
