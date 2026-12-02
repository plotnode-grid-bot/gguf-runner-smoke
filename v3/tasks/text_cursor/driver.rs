pub type Input = (String, String);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::text_cursor(&i.0, &i.1))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::text_cursor(&i.0, &i.1))
}

pub fn show(i: &Input) -> String {
    format!("text_cursor({:?}, {:?})", i.0, i.1)
}

fn c(t: &str, m: &str) -> Input {
    (t.to_string(), m.to_string())
}

pub fn public_examples() -> Vec<Input> {
    vec![c("abc", "HIxD"), c("ab", "LLB"), c("ab", "I")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        c("", ""),
        c("abc", ""),
        c("", "L"),
        c("", "R"),
        c("", "B"),
        c("", "D"),
        c("", "HE"),
        c("", "Ia"),
        c("", "IaIb"),
        c("abc", "L"),
        c("abc", "LLLL"),
        c("abc", "R"),
        c("abc", "HR"),
        c("abc", "HRRRR"),
        c("abc", "B"),
        c("abc", "BBBB"),
        c("abc", "D"),
        c("abc", "HD"),
        c("abc", "HDDDD"),
        c("abc", "LD"),
        c("abc", "LB"),
        c("abc", "HB"),
        c("abc", "Ix"),
        c("abc", "HIx"),
        c("abc", "LIx"),
        c("abc", "IB"),
        c("abc", "IL"),
        c("abc", "II"),
        c("abc", "IIIx"),
        c("abc", "I "),
        c("abc", "I~"),
        c("abc", "I\u{7f}"),
        c("abc", "I\t"),
        c("abc", "I\n"),
        c("abc", "I\u{1f}"),
        c("abc", "Ia\u{e9}"),
        c("abc", "Ix\u{e9}"),
        c("abc", "I\u{e9}"),
        c("abc", "l"),
        c("abc", "Lx"),
        c("abc", "Ll"),
        c("abc", "L R"),
        c("abc", " "),
        c("abc", "1"),
        c("abc", "IaX"),
        c("abc", "HE"),
        c("abc", "EH"),
        c("abc", "LLLIz"),
        c("a\u{e9}", ""),
        c("\u{e9}", "L"),
        c("a\tb", "E"),
        c("a\tb", "LB"),
        c("0123456789abcdef", ""),
        c("0123456789abcdef", "Ix"),
        c("0123456789abcdef", "IxIy"),
        c("0123456789abcdef", "IL"),
        c("0123456789abcdef", "IB"),
        c("0123456789abcdef", "I"),
        c("0123456789abcdef", "I\t"),
        c("0123456789abcdef", "BIx"),
        c("0123456789abcdef", "DIx"),
        c("0123456789abcdef", "HDIx"),
        c("0123456789abcdef", "LLBIxIy"),
        c("0123456789abcdef", "BBIxIyIz"),
        c("0123456789abcdeff", ""),
        c("0123456789abcdeff", "B"),
        c("0123456789abcde", "IxIy"),
        c("0123456789abcde", "HIxIy"),
        c("hello world", "HRRRRRDDDDDD"),
        c("hello", "EBBBBBBB"),
    ]
}

const TEXT: &[&str] = &["", "a", "ab", "abc", "hi there", "0123456789abcdef", "0123456789abcde", "x y", "\tz"];

pub fn random_case(rng: &mut Rng) -> Input {
    let mut text = rng.pick(TEXT).to_string();
    if rng.chance(1, 12) {
        text.push_str(rng.pick(&["0", "01", "\u{e9}", "zzzz"]));
    }
    let n = rng.below(14);
    let mut cmds = String::new();
    for _ in 0..n {
        match rng.below(14) {
            0 | 1 => cmds.push('L'),
            2 | 3 => cmds.push('R'),
            4 => cmds.push('H'),
            5 => cmds.push('E'),
            6 | 7 => cmds.push('B'),
            8 | 9 => cmds.push('D'),
            _ => {
                cmds.push('I');
                let ch = rng.pick(&['a', 'b', 'Z', ' ', 'L', 'B', 'I', 'D', '~', '0']);
                cmds.push(*ch);
            }
        }
    }
    if rng.chance(1, 10) {
        // One bad piece somewhere.
        let bad = *rng.pick(&["l", "x", " ", "7", "I", "I\t", "I\u{7f}", "\u{e9}", "I\u{e9}", "\n"]);
        let mut at = rng.below(cmds.len() as u64 + 1) as usize;
        // Keep the insert operand attached to its I.
        if at > 0 && cmds.as_bytes()[at - 1] == b'I' {
            at -= 1;
        }
        cmds.insert_str(at, bad);
    }
    (text, cmds)
}
