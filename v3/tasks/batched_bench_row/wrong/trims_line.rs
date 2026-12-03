// Breaks: nothing may come before the first | or after the last one. This version trims whitespace from the line first.
// Digits, then (when places > 0) a dot and exactly `places` digits.
// Returned scaled by 10^places. No sign, no leading zero, must fit a u64.
fn number(cell: &str, places: usize) -> Option<u64> {
    let (int, frac) = if places == 0 { (cell, "") } else { cell.split_once('.')? };
    let digits = |t: &str| t.bytes().all(|b| b.is_ascii_digit());
    if int.is_empty() || !digits(int) || !digits(frac) || frac.len() != places || (int.len() > 1 && int.starts_with('0')) {
        return None;
    }
    let whole = int.parse::<u64>().ok()?.checked_mul(10u64.pow(places as u32))?;
    whole.checked_add(if places == 0 { 0 } else { frac.parse::<u64>().ok()? })
}

pub fn batched_bench_row(line: &str) -> Option<Vec<u64>> {
    let cells: Vec<&str> = line.trim().strip_prefix('|')?.strip_suffix('|')?.split('|').collect();
    if cells.len() != 10 {
        return None;
    }
    let mut out = Vec::new();
    for (k, cell) in cells.iter().enumerate() {
        let places = if k < 4 { 0 } else if k % 2 == 0 { 3 } else { 2 };
        out.push(number(cell.trim_matches(' '), places)?);
    }
    let n_kv = out[0].checked_add(out[1])?.checked_mul(out[2])?;
    let parts = out[4].checked_add(out[6])?;
    if out[2] == 0 || n_kv != out[3] || out[8].abs_diff(parts) > 1 {
        return None;
    }
    Some(out)
}
