pub type Input = (u64, String);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::apply_ledger(i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::apply_ledger(i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("apply_ledger({}, {:?})", i.0, i.1)
}

fn case(start: u64, text: &str) -> Input {
    (start, text.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![case(0, "0 add 2"), case(7, "7 add 3\n7 add 1")]
}

pub fn edge_cases() -> Vec<Input> {
    let m = u64::MAX;
    vec![
        case(5, ""),
        case(5, "\n \n\t\n\r\n"),
        case(0, "0 add 1\n\n1 add 4"),
        case(0, "0 add 1\r\n1 add 2\r\n"),
        case(0, "0\tadd\t1"),
        case(0, "  0   add  1  "),
        case(3, "3 add 0"),
        case(0, "0 add 1\n0 add 1"),
        case(0, "1 add 1"),
        case(0, "0 add 01"),
        case(1, "01 add 1"),
        case(0, "00 add 1"),
        case(0, "+0 add 1"),
        case(0, "0 add +1"),
        case(0, "-0 add 1"),
        case(0, "0 ADD 1"),
        case(0, "0 Add 1"),
        case(0, "0 sub 1"),
        case(0, "0 add 1 extra"),
        case(0, "0 add 1 2"),
        case(0, "0 add"),
        case(0, "0"),
        case(0, "add 1"),
        case(m, "18446744073709551615 add 1"),
        case(m, "18446744073709551615 add 0"),
        case(m - 1, "18446744073709551614 add 1"),
        case(1, "1 add 18446744073709551614"),
        case(1, "1 add 18446744073709551615"),
        case(0, "0 add 18446744073709551616"),
        case(0, "0 add 99999999999999999999999"),
        case(0, "0 add 1\n1 add x"),
        case(10, "10 add 5\n15 add 5\n20 add 18446744073709551600"),
        case(0, "0 add 1\nbad\n1 add 1"),
        case(0, "0 add 1\n1 add 2\n1 add 2"),
    ]
}

fn num(rng: &mut Rng, v: u64, bad: bool) -> String {
    if !bad {
        return v.to_string();
    }
    match rng.below(5) {
        0 => format!("+{v}"),
        1 => format!("0{v}"),
        2 => format!("-{v}"),
        3 => format!("{v}x"),
        _ => "18446744073709551616".to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let m = u64::MAX;
    let start = match rng.below(4) {
        0 => 0,
        1 => rng.below(20),
        2 => m - rng.below(30),
        _ => rng.next_u64() >> rng.below(64),
    };
    let n_lines = rng.below(6) as usize;
    // At most one line carries a defect, so the outcome turns on one rule.
    let defect_line = if rng.chance(1, 2) && n_lines > 0 {
        Some(rng.below(n_lines as u64) as usize)
    } else {
        None
    };
    let mut current = start;
    let mut text = String::new();
    for k in 0..n_lines {
        if rng.chance(1, 6) {
            text.push_str(rng.pick(&["", " ", "\t", "\r", "  \t "]));
            text.push('\n');
        }
        let defect = if defect_line == Some(k) { Some(rng.below(8)) } else { None };
        let room = m - current;
        let mut amount = match rng.below(6) {
            0 => 0,
            1 | 2 => rng.below(20),
            3 => room,
            4 => room.saturating_sub(rng.below(3)),
            _ => rng.next_u64() >> rng.below(64),
        };
        if amount > room && defect != Some(0) && rng.chance(2, 3) {
            amount = room;
        }
        if defect == Some(0) && room < m {
            amount = room + 1 + rng.below(3).min(m - room - 1);
        }
        let base = if defect == Some(1) {
            match rng.below(3) {
                0 => current.wrapping_add(1),
                1 => current.wrapping_sub(1),
                _ => start,
            }
        } else {
            current
        };
        let mut fields = vec![
            num(rng, base, defect == Some(2)),
            "add".to_string(),
            num(rng, amount, defect == Some(3)),
        ];
        match defect {
            Some(4) => fields[1] = rng.pick(&["Add", "ADD", "sub", "adds", "add,"]).to_string(),
            Some(5) => fields.push(rng.pick(&["x", "0", "add", "1"]).to_string()),
            Some(6) => {
                let drop = rng.below(3) as usize;
                fields.remove(drop);
            }
            _ => {}
        }
        let mut line = String::new();
        if rng.chance(1, 5) {
            line.push_str(rng.pick(&[" ", "\t", "  "]));
        }
        for (j, f) in fields.iter().enumerate() {
            if j > 0 {
                line.push_str(rng.pick(&[" ", " ", " ", "  ", "\t", " \t"]));
            }
            line.push_str(f);
        }
        if rng.chance(1, 5) {
            line.push_str(rng.pick(&[" ", "\t", "\r", " \r"]));
        }
        text.push_str(&line);
        if k + 1 < n_lines || rng.chance(1, 4) {
            text.push('\n');
        }
        if defect.is_none() || defect == Some(7) {
            match current.checked_add(amount) {
                Some(v) if base == current => current = v,
                _ => {}
            }
        }
    }
    (start, text)
}
