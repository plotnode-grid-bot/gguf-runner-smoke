// Breaks: exactly one space after the colon and nothing else around the value. This version trims the value, so extra spaces and a carriage return pass.
const RSS: &str = "Maximum resident set size (kbytes): ";
const WALL: &str = "Elapsed (wall clock) time (h:mm:ss or m:ss): ";
const EXIT: &str = "Exit status: ";

// Decimal digits, no leading zero, value at most max.
fn whole(s: &str, max: u64) -> Option<u64> {
    let ok = !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) && !(s.len() > 1 && s.starts_with('0'));
    s.parse::<u64>().ok().filter(|&v| ok && v <= max)
}

// Exactly two digits, value at most max.
fn two(s: &str, max: u64) -> Option<u64> {
    s.parse::<u64>().ok().filter(|&v| s.len() == 2 && s.bytes().all(|b| b.is_ascii_digit()) && v <= max)
}

// Elapsed time in hundredths of a second.
fn elapsed(v: &str) -> Option<u64> {
    match v.split(':').collect::<Vec<_>>()[..] {
        [m, rest] => {
            let (s, c) = rest.split_once('.')?;
            Some(whole(m, 59)? * 6000 + two(s, 59)? * 100 + two(c, 99)?)
        }
        [h, m, s] => {
            let h = whole(h, u64::MAX).filter(|&h| h > 0)?;
            h.checked_mul(360000)?.checked_add(two(m, 59)? * 6000 + two(s, 59)? * 100)
        }
        _ => None,
    }
}

pub fn gnu_time_block(text: &str) -> Option<(u64, u64, u32, Option<u32>)> {
    let (mut rss, mut wall, mut exit, mut header) = (vec![], vec![], vec![], None);
    for (i, line) in text.split('\n').enumerate() {
        if let Some(body) = line.strip_prefix('\t') {
            for (label, list) in [(RSS, &mut rss), (WALL, &mut wall), (EXIT, &mut exit)] {
                if body.starts_with(&label[..label.len() - 1]) {
                    list.push(body.strip_prefix(label)?.trim());
                }
            }
        } else if let (0, Some(n)) = (i, line.strip_prefix("Command terminated by signal ")) {
            header = Some((true, whole(n, 64).filter(|&n| n > 0)?));
        } else if let (0, Some(n)) = (i, line.strip_prefix("Command exited with non-zero status ")) {
            header = Some((false, whole(n, 255).filter(|&n| n > 0)?));
        } else if !line.is_empty() {
            return None;
        }
    }
    if rss.len() != 1 || wall.len() != 1 || exit.len() != 1 {
        return None;
    }
    let (rss, wall, exit) = (whole(rss[0], u64::MAX)?, elapsed(wall[0])?, whole(exit[0], 255)?);
    match header {
        None if exit != 0 => None,
        Some((false, n)) if n != exit => None,
        Some((true, n)) => Some((rss, wall, exit as u32, Some(n as u32))),
        _ => Some((rss, wall, exit as u32, None)),
    }
}
