pub type Input = (Vec<(i32, i32)>, Vec<(i32, i32)>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::interval_difference(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::interval_difference(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("interval_difference({:?}, {:?})", i.0, i.1)
}

fn c(k: &[(i32, i32)], r: &[(i32, i32)]) -> Input {
    (k.to_vec(), r.to_vec())
}

pub fn public_examples() -> Vec<Input> {
    vec![c(&[(0, 10)], &[(3, 5)]), c(&[(0, 2), (2, 4)], &[])]
}

pub fn edge_cases() -> Vec<Input> {
    let (lo, hi) = (i32::MIN, i32::MAX);
    vec![
        c(&[], &[]),
        c(&[], &[(0, 5)]),
        c(&[(5, 5)], &[]),
        c(&[(5, 2)], &[]),
        c(&[(0, 4)], &[(3, 1)]),
        c(&[(0, 4)], &[(2, 2)]),
        c(&[(0, 4)], &[(0, 4)]),
        c(&[(0, 4)], &[(-5, 10)]),
        c(&[(0, 4)], &[(4, 8)]),
        c(&[(0, 4)], &[(-3, 0)]),
        c(&[(0, 4)], &[(3, 4)]),
        c(&[(0, 4)], &[(0, 1)]),
        c(&[(0, 10)], &[(2, 3), (5, 6)]),
        c(&[(0, 10)], &[(5, 6), (2, 3)]),
        c(&[(0, 10)], &[(2, 4), (4, 6)]),
        c(&[(0, 10)], &[(2, 5), (3, 4)]),
        c(&[(1, 3), (3, 5)], &[]),
        c(&[(3, 5), (1, 3)], &[]),
        c(&[(1, 3), (4, 5)], &[]),
        c(&[(1, 6), (2, 3)], &[]),
        c(&[(1, 3), (1, 3)], &[(2, 3)]),
        c(&[(0, 3), (5, 8)], &[(2, 6)]),
        c(&[(0, 3), (3, 8)], &[(3, 4)]),
        c(&[(lo, hi)], &[]),
        c(&[(lo, hi)], &[(0, 1)]),
        c(&[(lo, hi)], &[(lo, hi)]),
        c(&[(lo, 0)], &[(lo, lo + 1)]),
        c(&[(hi - 1, hi)], &[]),
        c(&[(hi - 3, hi)], &[(hi - 1, hi)]),
        c(&[(lo, lo + 2)], &[(lo + 1, hi)]),
        c(&[(hi, lo)], &[]),
    ]
}

fn pair(rng: &mut Rng, base: i64, width: i64) -> (i32, i32) {
    let a = base + rng.below(width as u64) as i64;
    let b = if rng.chance(1, 8) {
        a - rng.below(3) as i64
    } else {
        a + 1 + rng.below(6) as i64
    };
    let clamp = |v: i64| v.clamp(i32::MIN as i64, i32::MAX as i64) as i32;
    (clamp(a), clamp(b))
}

fn list(rng: &mut Rng, base: i64, width: i64) -> Vec<(i32, i32)> {
    let n = rng.below(5);
    let mut v: Vec<(i32, i32)> = Vec::new();
    for _ in 0..n {
        let p = match v.last() {
            // Touch or overlap the previous range on purpose.
            Some(&(_, e)) if rng.chance(1, 3) => {
                let start = e as i64 - rng.below(2) as i64;
                (start.clamp(i32::MIN as i64, i32::MAX as i64) as i32, e.saturating_add(1 + rng.below(4) as i32))
            }
            _ => pair(rng, base, width),
        };
        v.push(p);
    }
    if rng.chance(1, 2) {
        for k in (1..v.len()).rev() {
            let j = rng.below(k as u64 + 1) as usize;
            v.swap(k, j);
        }
    }
    v
}

pub fn random_case(rng: &mut Rng) -> Input {
    let (base, width) = match rng.below(8) {
        0 => (i32::MIN as i64, 12),
        1 => (i32::MAX as i64 - 12, 12),
        2 => (-6, 12),
        _ => (0, 14),
    };
    let mut keep = list(rng, base, width);
    let remove = list(rng, base, width);
    if rng.chance(1, 20) {
        keep.push((i32::MIN, i32::MAX));
    }
    (keep, remove)
}
