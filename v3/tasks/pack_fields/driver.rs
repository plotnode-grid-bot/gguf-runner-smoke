pub type Input = (Vec<u32>, Vec<u64>);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::pack_fields(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::pack_fields(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("pack_fields(&{:?}, &{:?})", i.0, i.1)
}

fn c(w: &[u32], v: &[u64]) -> Input {
    (w.to_vec(), v.to_vec())
}

pub fn public_examples() -> Vec<Input> {
    vec![c(&[4, 4], &[1, 2]), c(&[3], &[8])]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        c(&[], &[]),
        c(&[1], &[]),
        c(&[], &[0]),
        c(&[1, 1], &[1]),
        c(&[1], &[1]),
        c(&[1], &[2]),
        c(&[0], &[0]),
        c(&[0, 8], &[0, 1]),
        c(&[64], &[m]),
        c(&[64], &[0]),
        c(&[65], &[0]),
        c(&[63], &[m >> 1]),
        c(&[63], &[1 << 63]),
        c(&[63, 1], &[0, 1]),
        c(&[63, 2], &[0, 1]),
        c(&[32, 32], &[1, 1]),
        c(&[32, 32, 1], &[0, 0, 0]),
        c(&[8, 8], &[255, 256]),
        c(&[8, 8], &[256, 255]),
        c(&[u32::MAX], &[0]),
        c(&[u32::MAX, 2], &[0, 0]),
        c(&[2, u32::MAX], &[0, 0]),
        c(&[40, u32::MAX - 30], &[0, 0]),
        c(&[1, 2, 3], &[1, 3, 7]),
        c(&[3, 2, 1], &[7, 3, 1]),
        c(&[16, 16, 16, 16], &[0xffff, 0, 0xffff, 1]),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(6) as usize;
    // Half the cases use only sane widths and fitting values, so the
    // packing itself is tested often, not only the error rules.
    let clean = rng.chance(1, 2);
    let mut widths: Vec<u32> = Vec::new();
    for _ in 0..n {
        widths.push(match if clean { 15 } else { rng.below(16) } {
            0 => 0,
            1 => 64,
            2 => 63,
            3 => 65,
            4 if rng.chance(1, 2) => u32::MAX - rng.below(40) as u32,
            5 | 6 => rng.between(20, 40) as u32,
            _ => rng.between(1, 14) as u32,
        });
    }
    if n > 0 && rng.chance(1, 3) {
        // Make the widths add up to exactly 64, or one more.
        let others: u64 = widths[..n - 1].iter().map(|&w| w as u64).sum();
        if others < 64 {
            widths[n - 1] = (64 - others + rng.below(2)) as u32;
        }
    }
    let mut values: Vec<u64> = Vec::new();
    for &w in &widths {
        let w = w.min(64) as u64;
        let top = if w >= 64 { u64::MAX } else { (1u64 << w) - 1 };
        values.push(match if clean { 3 + rng.below(7) } else { rng.below(10) } {
            0 => top,
            1 => top.saturating_add(1),
            2 => u64::MAX,
            3 => 0,
            _ => rng.next_u64() & top,
        });
    }
    if !clean && rng.chance(1, 8) {
        if rng.chance(1, 2) {
            values.push(rng.below(2));
        } else {
            values.pop();
        }
    }
    (widths, values)
}
