// Breaks: the order of checks. Missing keys are reported only after every pair passed step 1. This version reports a missing key first.
const REQUIRED: [&str; 12] = [
    "elapsed_sec", "error", "eval_tokens", "gen_tps", "id", "passed",
    "prompt_tokens", "prompt_tps", "rss_kib", "task", "tests_passed", "tests_run",
];

// Whole number (no leading zero, fits u64), optionally with a dot and digits.
fn number(v: &str, decimal: bool) -> bool {
    let (int, frac) = match v.split_once('.') {
        Some((i, f)) if decimal => (i, Some(f)),
        _ => (v, None),
    };
    let digits = |t: &str| !t.is_empty() && t.bytes().all(|b| b.is_ascii_digit());
    digits(int) && !(int.len() > 1 && int.starts_with('0')) && frac.map_or(true, digits)
        && (decimal || int.parse::<u64>().is_ok())
}

fn good(key: &str, v: &str) -> bool {
    match key {
        "id" | "task" => v.len() >= 3 && v.starts_with('"') && v.ends_with('"') && {
            let inner = &v[1..v.len() - 1];
            inner.bytes().next().map_or(false, |b| b.is_ascii_lowercase() || b.is_ascii_digit())
                && inner.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b"-_.".contains(&b))
        },
        "passed" => v == "true" || v == "false",
        "repaired" => v == "true" || v == "false" || v == "null",
        "error" => v == "null" || v == "\"compile\"" || v == "\"no-code\"",
        "elapsed_sec" => number(v, true),
        "gen_tps" | "prompt_tps" => v == "null" || number(v, true),
        "rss_kib" | "tests_run" | "tests_passed" => number(v, false),
        "eval_tokens" | "prompt_tokens" => v == "null" || number(v, false),
        _ => key.starts_with("attempt0_"),
    }
}

pub fn metrics_record(fields: &[(String, String)]) -> Result<(), String> {
    if let Some(name) = REQUIRED.iter().find(|n| !fields.iter().any(|(k, _)| k == *n)) {
        return Err(format!("missing:{name}"));
    }
    for (i, (key, v)) in fields.iter().enumerate() {
        if !REQUIRED.contains(&key.as_str()) && key != "repaired" && !key.starts_with("attempt0_") {
            return Err(format!("unknown:{key}"));
        }
        if fields[..i].iter().any(|(k, _)| k == key) {
            return Err(format!("duplicate:{key}"));
        }
        if !good(key, v) {
            return Err(format!("value:{key}"));
        }
    }
    let get = |name: &str| fields.iter().find(|(k, _)| k == name).map(|(_, v)| v.as_str());
    if let Some(name) = REQUIRED.iter().find(|n| get(n).is_none()) {
        return Err(format!("missing:{name}"));
    }
    let int = |name: &str| get(name).and_then(|v| v.parse::<u64>().ok());
    let (run, ok) = (int("tests_run"), int("tests_passed"));
    let clean = get("error") == Some("null");
    if ok > run {
        return Err("rule:tests".to_string());
    }
    if !clean && run != Some(0) {
        return Err("rule:error_tests".to_string());
    }
    if (get("passed") == Some("true")) != (clean && run > Some(0) && ok == run) {
        return Err("rule:passed".to_string());
    }
    if (get("prompt_tokens") == Some("null")) != (get("eval_tokens") == Some("null")) {
        return Err("rule:tokens".to_string());
    }
    Ok(())
}
