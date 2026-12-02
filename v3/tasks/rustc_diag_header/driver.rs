pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::rustc_diag_header(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::rustc_diag_header(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("rustc_diag_header({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        s("error[E0425]: cannot find value `x` in this scope\n --> src/main.rs:7:13\n  |"),
        s("warning: unused import: `std::fmt`"),
        s("error[E12]: bad"),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        // Real header and next line, from results/ (cargo test output of stored model answers).
        s("error[E0277]: can't compare `&u32` with `u32`\n  --> src/lib.rs:52:45"),
        s("error: expected one of `async`, `|`, or `||`, found `{`\n --> src/lib.rs:8:20"),
        s("error[E0308]: arguments to this function are incorrect\n  --> tests/check.rs:51:16"),
        s("help: the return type of this call is `u32` due to the type of the argument passed\n  --> src/lib.rs:16:26"),
        s("error: could not compile `sol` (lib test) due to 3 previous errors\nerror: expected `{`, found `;`"),
        s("error: could not compile `sol` (lib) due to 1 previous error\nerror: expected identifier, found keyword `move`"),
        s("warning: build failed, waiting for other jobs to finish...\nerror: could not compile `sol` (lib test) due to 3 previous errors"),
        s("error[E0384]: cannot assign to immutable argument `x`\n  --> src/lib.rs:40:9"),
        s("error: could not compile `sol` (lib) due to 2 previous errors\nwarning: build failed, waiting for other jobs to finish..."),
        s("error[E0308]: `?` operator has incompatible types\n  --> lib.rs:57:48"),
        s("error[E0603]: function `grid_walk` is private\n --> tests/check.rs:1:10"),
        s("error: could not compile `sol` (lib test) due to 3 previous errors\nnote: run with `RUST_BACKTRACE=1` environment variable to display a backtrace"),
        s("error[E0308]: mismatched types\n --> lib.rs:5:45"),
        s("error: this file contains an unclosed delimiter\n  --> lib.rs:68:28"),
        s("error: could not compile `sol` (lib test) due to 2 previous errors\nerror[E0384]: cannot assign to immutable argument `x`"),
        s("error: could not compile `sol` (lib) due to 1 previous error\nwarning: function `grid_walk` is never used"),
        s("error[E0308]: mismatched types\n  --> src/lib.rs:14:17"),
        s("error[E0308]: mismatched types\n  --> src/lib.rs:10:35"),
        s("error: could not compile `sol` (lib test) due to 4 previous errors\nwarning: variable does not need to be mutable"),
        s("error: this file contains an unclosed delimiter\n  --> src/lib.rs:51:27"),
        s("error: could not compile `sol` (lib) due to 2 previous errors\nerror: expected item after doc comment"),
        s("error[E0433]: cannot find type `Ordering` in this scope\n  --> lib.rs:22:13"),
        s("error: identifiers cannot contain emoji: `⁉`\n  --> src/lib.rs:16:68"),
        s("error: identifiers cannot contain emoji: `⁉str`\n  --> src/lib.rs:23:83"),
        // Real: rustc points into std sources with a line and no column, or with column 0.
        s("note: required by a bound in `core::str::<impl str>::parse`\n  --> /rustc/0ef1bc386059596dada8fb65b50425aab2ea637a/library/core/src/str/mod.rs:27"),
        s("note: `Option<_>` does not implement `Not`\n  --> /rustc/0ef1bc386059596dada8fb65b50425aab2ea637a/library/core/src/option.rs:598:0"),
        s("error: x\n --> a.rs:5"),
        s("error: x\n --> a.rs:5:00"),
        s("error: x\n --> a.rs:00:5"),
        s("error: x\n --> a.rs:x:5"),
        s("error: x\n --> a.rs:0:5"),
        s("error: x\n --> a.rs:5:"),
        s("error: x\n --> 1:2:3"),
        s("error: x\n --> 12:5"),
        s("error: x\n --> a.rs:1:2:3"),
        s(""),
        s("\n --> a.rs:1:1"),
        s("error: x"),
        s("error:x"),
        s("error:  x"),
        s("error : x"),
        s("error: "),
        s("error:"),
        s("error: x "),
        s("error: x\r"),
        s("error: x\r\n --> a.rs:1:1"),
        s("error: x\t"),
        s("Error: x"),
        s("ERROR: x"),
        s("errors: x"),
        s("warn: x"),
        s("failure-note: x"),
        s("  = note: x"),
        s("error[E0000]: x"),
        s("error[E9999]: x"),
        s("error[E030]: x"),
        s("error[E03080]: x"),
        s("error[e0308]: x"),
        s("error[0308]: x"),
        s("error[E030x]: x"),
        s("error[E0308: x"),
        s("error [E0308]: x"),
        s("error[E0308] : x"),
        s("error[E+308]: x"),
        s("error[E\u{663}308]: x"),
        s("error[E03é]: x"),
        s("warning[E0308]: x"),
        s("note[E0308]: x"),
        s("help[E0308]: x"),
        s("error[unused]: x"),
        s("error: x\n --> a.rs:1:1"),
        s("error: x\n-->a.rs:1:1"),
        s("error: x\n--> a.rs:1:1"),
        s("error: x\n -->a.rs:1:1"),
        s("error: x\n -->  a.rs:1:1"),
        s("error: x\n\t--> a.rs:1:1"),
        s("error: x\n -> a.rs:1:1"),
        s("error: x\n --> a.rs:0:1"),
        s("error: x\n --> a.rs:1:0"),
        s("error: x\n --> a.rs:01:1"),
        s("error: x\n --> a.rs:1:+1"),
        s("error: x\n --> a.rs:4294967295:4294967295"),
        s("error: x\n --> a.rs:4294967296:1"),
        s("error: x\n --> a.rs:1"),
        s("error: x\n --> a.rs"),
        s("error: x\n --> :1:1"),
        s("error: x\n --> my file.rs:1:1"),
        s("error: x\n --> C:\\src\\lib.rs:3:9"),
        s("error: x\n --> a:b:c.rs:3:9"),
        s("error: x\n --> a.rs:1:1 "),
        s("error: x\n --> a.rs:1:1\r"),
        s("error: x\n --> a.rs::1"),
        s("error: x\n  |"),
        s("error: x\n\n --> a.rs:1:1"),
        s("error: x\nerror: y\n --> a.rs:1:1"),
        s("error: x\n --> a.rs:1:1\n --> b.rs:0:0"),
    ]
}

const MESSAGES: &[&str] = &[
    "mismatched types",
    "cannot find value `hi2` in this scope",
    "unused variable: `x`",
    "could not compile `sol` (lib) due to 1 previous error",
    "expected one of `async`, `|`, or `||`, found `{`",
    "identifiers cannot contain emoji: `⁉str`",
    "this file contains an unclosed delimiter",
    "x",
    "a: b: c",
    "build failed, waiting for other jobs to finish...",
];
const PATHS: &[&str] = &[
    "src/lib.rs", "lib.rs", "tests/check.rs", "/rustc/2b8a1c/library/core/src/str/mod.rs", "C:\\x\\y.rs", "a:b.rs", "é.rs",
];

fn positive_text(rng: &mut Rng, bad: bool) -> String {
    if bad {
        return rng.pick(&["0", "01", "00", "+1", "+7", "+42", "-1", "", "1a", "4294967296", "99999999999", " 1", "1.5"]).to_string();
    }
    match rng.below(4) {
        0 => "1".to_string(),
        1 => "4294967295".to_string(),
        2 => (1 + (rng.next_u64() >> 32)).min(4294967295).to_string(),
        _ => (1 + rng.below(300)).to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let defect = if rng.chance(1, 2) { rng.below(12) } else { 99 };
    let level = if defect == 0 {
        *rng.pick(&["Error", "ERROR", "errors", "warn", "Warning", "failure-note", "info", " error", "  = note", "error "])
    } else {
        *rng.pick(&["error", "error", "error", "warning", "note", "help"])
    };
    let mut t = level.to_string();
    let with_code = defect == 1 || (level == "error" && rng.chance(1, 2));
    if with_code {
        if defect == 2 {
            t.push_str(rng.pick(&["[E308]", "[E03080]", "[e0308]", "[0308]", "[E030x]", "[E0308", " [E0308]", "[E+308]", "[E 308]", "[unused]", "[]"]));
        } else {
            let r = rng.below(10000);
            t.push_str(&format!("[E{:04}]", rng.pick(&[0, 9999, r, 308, 425])));
        }
    }
    t.push_str(if defect == 3 { *rng.pick(&[":", ":  ", " : ", ":\t", ";  ", " "]) } else { ": " });
    let msg = rng.pick(MESSAGES).to_string();
    t.push_str(&match defect {
        4 => rng.pick(&["".to_string(), format!(" {msg}"), format!("{msg} "), format!("{msg}\t"), format!("{msg}\r"), "\t".to_string()]).clone(),
        _ => msg,
    });
    match rng.below(5) {
        0 => return (t,),
        1 => {
            t.push('\n');
            t.push_str(rng.pick(&["  |", "", "error: y", "   = note: z", "\t--> a.rs:1:1", " -> a.rs:1:1"]));
        }
        _ => {
            t.push('\n');
            let lead = if defect == 5 { *rng.pick(&["", "\t", " \t"]) } else { *rng.pick(&[" ", "  ", "   "]) };
            t.push_str(lead);
            t.push_str(if defect == 6 { *rng.pick(&["-->", "-->  ", "--> \t", "-->\t"]) } else { "--> " });
            let path = match defect {
                7 => rng.pick(&["", "my file.rs", "a\tb.rs", " src/lib.rs"]).to_string(),
                _ => rng.pick(PATHS).to_string(),
            };
            t.push_str(&path);
            let line = positive_text(rng, defect == 8);
            let col = if defect != 9 && rng.chance(1, 8) { "0".to_string() } else { positive_text(rng, defect == 9) };
            match defect {
                10 => t.push_str(&rng.pick(&[format!(":{line}"), String::new(), format!(":{line}:{col}:"), format!(":{line}::{col}")]).clone()),
                _ if rng.chance(1, 4) => t.push_str(&format!(":{line}")),
                _ => t.push_str(&format!(":{line}:{col}")),
            }
            if defect == 11 {
                t.push_str(rng.pick(&[" ", "\r", "\t", ":", " x"]));
            }
        }
    }
    if rng.chance(1, 3) {
        t.push('\n');
        t.push_str(rng.pick(&["  |", " --> b.rs:0:0", "error: z", ""]));
    }
    (t,)
}
