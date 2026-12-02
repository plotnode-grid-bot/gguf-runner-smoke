pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::kv_line(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::kv_line(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("kv_line({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("a = 1\nb=\"x # y\" # note\n\n# skip\na=2"), s("a=b\"c"), s("novalue"), s("")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        s("\n"),
        s("  \n\t\n"),
        s("# only"),
        s("  # indented comment\na=1"),
        s("a=1"),
        s("a=1\n"),
        s("a=1\r\nb=2"),
        s("a=\r"),
        s("a="),
        s("a=   "),
        s("a= # c"),
        s("a=#"),
        s("a=\"\""),
        s("a=\"\" "),
        s("a=\"\" # c"),
        s("a=\"\"#c"),
        s("a=\"\"x"),
        s("a=\"x\" y"),
        s("a=\"x\"\"y\""),
        s("a=\"x"),
        s("a=\""),
        s("a=\"x\\"),
        s("a=\"x\\\""),
        s("a=\"x\\\"y\""),
        s("a=\"x\\\\y\""),
        s("a=\"x\\ny\""),
        s("a=\"x\\ty\""),
        s("a=\"\\\\\""),
        s("a=\"\\\"\""),
        s("a=\"  pad  \""),
        s("a=\"p # q\""),
        s("a=\"p = q\""),
        s("a=\"p\\\\\" # \\"),
        s("a=p\\q"),
        s("a=p\\"),
        s("a=b=c"),
        s("a==b"),
        s("a = b # c # d"),
        s("a = b c  d  "),
        s("a=b#c"),
        s("a=b \"c\""),
        s("a=b\""),
        s("a=\"b\" \"c\""),
        s("a =1"),
        s("a\t=\t1"),
        s("a b=1"),
        s("=1"),
        s(" =1"),
        s("a"),
        s("a # c=1"),
        s("a#b=1"),
        s("k.1-x_Z=v"),
        s("k$=1"),
        s("é=1"),
        s("a=é\"€\""),
        s("a=é # €"),
        s("a=\"é€\""),
        s("a=1\na=2"),
        s("a=1\nb=2\na=3"),
        s("a=1\nb=2\nb=3\na=4"),
        s("a=1\nA=2"),
        s("b=1\na=2\nb=\"q\"\nc=\nb=z"),
        s("a=1\nbad\nb=2"),
        s("a=1\na=\"bad"),
        s("a=1\n# a=2"),
        s("a=1\n  # a=2\n\n\t\nb=3  # x"),
    ]
}

const KEYS: &[&str] = &["a", "b", "a", "k.1", "x-y", "_z", "A", "k2"];
const PLAIN: &[&str] = &["1", "", "hello", "a b", "x=y", "p\\q", "é", "x  y", "0", "\\"];
const QUOTED: &[&str] = &["", "hi", " pad ", "a # b", "x=y", "q\"r", "b\\s", "é€", "#", "  ", "\\\"", "a\"b\\c"];

fn quote(v: &str) -> String {
    format!("\"{}\"", v.replace('\\', "\\\\").replace('"', "\\\""))
}

fn ws(rng: &mut Rng) -> &'static str {
    *rng.pick(&["", "", " ", "  ", "\t", " \t"])
}

pub fn random_case(rng: &mut Rng) -> Input {
    let n = rng.below(6) as usize;
    let defect_line = if rng.chance(1, 2) && n > 0 { Some(rng.below(n as u64) as usize) } else { None };
    let mut text = String::new();
    for k in 0..n {
        match rng.below(8) {
            0 => {
                text.push('\n');
                continue;
            }
            1 => {
                text.push_str(ws(rng));
                text.push_str("# ");
                text.push_str(*rng.pick(&["note", "a=1", "\"q", ""]));
                text.push('\n');
                continue;
            }
            _ => {}
        }
        let key = rng.pick(KEYS).to_string();
        let quoted = rng.chance(1, 2);
        let mut value = if quoted { quote(rng.pick(QUOTED)) } else { rng.pick(PLAIN).to_string() };
        let mut key_text = key.clone();
        let mut comment = if rng.chance(1, 4) { format!("{}# {}", ws(rng), rng.pick(&["c", "x=\"", ""])) } else { String::new() };
        if defect_line == Some(k) {
            match rng.below(10) {
                0 => key_text = format!("{} x", key),
                1 => key_text = String::new(),
                2 => value = format!("{}{}", value, rng.pick(&["x", "\"", " y"])),
                3 => value = if quoted { value[..value.len() - 1].to_string() } else { "\"open".to_string() },
                4 => value = "\"a\\qb\"".to_string(),
                5 => value = "\"tail\\\"".to_string(),
                6 => value = "b\"c".to_string(),
                7 => key_text = format!("{}$", key),
                8 => {
                    text.push_str(&key);
                    text.push('\n');
                    continue;
                }
                _ => comment = "x".to_string(),
            }
        }
        text.push_str(ws(rng));
        text.push_str(&key_text);
        text.push_str(ws(rng));
        text.push('=');
        text.push_str(ws(rng));
        text.push_str(&value);
        if defect_line == Some(k) && comment == "x" {
            text.push_str(" x");
        } else {
            if quoted || !comment.is_empty() {
                text.push_str(ws(rng));
            }
            text.push_str(&comment);
        }
        if !quoted && comment.is_empty() {
            text.push_str(ws(rng));
        }
        if k + 1 < n || rng.chance(1, 3) {
            text.push_str(rng.pick(&["\n", "\n", "\n", "\r\n"]));
        }
    }
    (text,)
}
