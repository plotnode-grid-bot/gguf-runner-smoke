pub type Input = (String, String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::join_path(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::join_path(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("join_path({:?}, {:?})", i.0, i.1)
}

fn c(b: &str, r: &str) -> Input {
    (b.to_string(), r.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![c("/srv/app", "x/./y/../z"), c("/srv", "a/../.."), c("/", "a/..")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("/", ""), c("/srv", ""), c("/", "."), c("/srv", "."), c("/", ".."), c("/srv", ".."), c("/srv/app", ".."), c("/", "a"), c("/srv", "a"),
        c("/", "a/b"), c("/srv/app", "a/b"), c("/srv", "a/"), c("/", "a/"), c("/srv", "a//"), c("/srv", "/"), c("/", "/"), c("/srv", "//"),
        c("/srv", "/a"), c("/srv", "a//b"), c("/srv", "a/b/"), c("/srv", "./"), c("/srv", "../"), c("/srv", "a/../"), c("/srv", "a/../b"),
        c("/srv", "a/b/../.."), c("/srv", "a/b/../../.."), c("/srv", "a/b/../c/../.."), c("/srv", "../a"), c("/srv", "a/../../b"),
        c("/srv", ".././a"), c("/srv", "./.."), c("/srv", "..."), c("/srv", "..a"), c("/srv", "a.."), c("/srv", ".a"), c("/srv", "a."),
        c("/srv", ".../.."), c("/srv", "..../a"), c("/srv", "a/.../b"), c("/srv", "a b"), c("/srv", " "), c("/srv", "a/ /b"), c("/srv", "a\\b"),
        c("/srv", "a\\..\\b"), c("/srv", "~"), c("/srv", "a:b"), c("/", "a/b/.."), c("/", "a/b/../.."), c("/", "a/b/../../.."), c("/", "./a/./b/."),
        c("/srv", "./././"), c("/srv", "././."), c("/srv", "a/./b/./c/./"), c("/a/b/c", "d/../../.."), c("/a/b/c", "d/e/../.."), c("/a/b/c", "x/../y/../z"),
        c("/srv", "\u{e9}/\u{20ac}"), c("/srv", "a/\u{e9}/.."), c("/srv", "a/b/c/d/e/f/g/h/../../../../../../../.."),
        c("/srv", "a/b/c/d/e/f/g/h/../../../../../../../../.."), c("/srv", ".//a"), c("/srv", "a/./"), c("/srv", "./a/"), c("/srv", "a//"),
    ]
}

const SEGS: &[&str] = &[
    "a", "b", "x1", "data", ".", ".", "..", "..", "..", "...", "..a", "a.", ".a", " ", "a b", "\u{e9}", "a\\b", "~",
];
const BASES: &[&str] = &["/", "/srv", "/srv/app", "/a/b/c", "/x"];

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(7);
    let mut parts: Vec<String> = Vec::new();
    for _ in 0..n {
        parts.push(rng.pick(SEGS).to_string());
    }
    // Keep ".." mostly valid: drop a ".." that would go above the base, most of the time.
    if rng.chance(5, 6) {
        let mut depth = 0i32;
        parts.retain(|p| {
            if p == ".." {
                if depth == 0 {
                    return false;
                }
                depth -= 1;
            } else if p != "." {
                depth += 1;
            }
            true
        });
    }
    let mut rel = parts.join("/");
    match rng.below(24) {
        0 => rel.push('/'),
        1 => rel.insert(0, '/'),
        2 => rel.push_str("//"),
        3 => rel = rel.replacen('/', "//", 1),
        4 => rel = "/".to_string(),
        5 => rel = String::new(),
        6 => rel.push_str("/.."),
        7 => rel.push_str("/../.."),
        8 => rel.insert_str(0, "../"),
        _ => {}
    }
    (rng.pick(BASES).to_string(), rel)
}
