pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::bracket_depths(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::bracket_depths(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("bracket_depths({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("(([]))"), s("{[()()]}"), s("([)]")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s(""),
        s("()"),
        s("[]"),
        s("{}"),
        s("()()()"),
        s("((()))"),
        s("[[[[]]]]"),
        s("{{}}{{{}}}"),
        s("([{}])"),
        s("{[(" ),
        s("([{"),
        s(")("),
        s("]"),
        s("}"),
        s("("),
        s("(()"),
        s("())"),
        s("(]"),
        s("[}"),
        s("{)"),
        s("([)](){}"),
        s("{[}]"),
        s("(( ))"),
        s(" "),
        s("()\n"),
        s("\t()"),
        s("(a)"),
        s("(1)"),
        s("<>"),
        s("(\u{e9})"),
        s("\u{ff08}\u{ff09}"),
        s("(())[[[]]]{}"),
        s("((([])))[{}]"),
        s("[(([]))]"),
        s("({[]})({[]})"),
        s("(()())(()(()))"),
        s("[]{}()[[{{(())}}]]"),
        s("((((((((((()))))))))))"),
        s("{(}"),
        s("(){[}]"),
        s("(()[])]"),
    ]
}

pub fn random_case(rng: &mut Rng) -> Input {
    const OPEN: [char; 3] = ['(', '[', '{'];
    const CLOSE: [char; 3] = [')', ']', '}'];
    let target = rng.below(14) as usize;
    let mut out: Vec<char> = Vec::new();
    let mut stack: Vec<usize> = Vec::new();
    // Bias toward one kind so that depth per kind differs from total depth.
    let fav = rng.below(3) as usize;
    while out.len() < target || !stack.is_empty() {
        let can_open = out.len() + stack.len() < target.max(1) * 2;
        let open = stack.is_empty() || (can_open && out.len() < target && rng.chance(3, 5));
        if open {
            let k = if rng.chance(1, 2) { fav } else { rng.below(3) as usize };
            stack.push(k);
            out.push(OPEN[k]);
        } else {
            out.push(CLOSE[stack.pop().unwrap()]);
        }
        if out.len() > 40 {
            break;
        }
    }
    if rng.chance(1, 3) && !out.is_empty() {
        let at = rng.below(out.len() as u64) as usize;
        match rng.below(6) {
            0 => {
                out.remove(at);
            }
            1 => {
                let k = rng.below(3) as usize;
                out[at] = if rng.chance(1, 2) { OPEN[k] } else { CLOSE[k] };
            }
            2 => {
                let c = *rng.pick(&[' ', 'a', '<', '\n', '\u{e9}', '0']);
                out.insert(at, c);
            }
            3 => {
                let c = *rng.pick(&CLOSE);
                out.insert(at, c);
            }
            4 => {
                let c = *rng.pick(&OPEN);
                out.push(c);
            }
            _ => {
                let last = out.len() - 1;
                out.swap(at, last);
            }
        }
    }
    (out.into_iter().collect(),)
}
