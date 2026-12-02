// Breaks: a full bucket resets its timer to t. This version only resets it when a whole refill_every has passed, so a refill can come early.
pub fn rate_limiter(times: &[u32], capacity: u32, refill_every: u32) -> Option<Vec<bool>> {
    if capacity == 0 || refill_every == 0 || times.windows(2).any(|p| p[0] > p[1]) {
        return None;
    }
    let cap = capacity as u64;
    let step = refill_every as u64;
    let mut tokens = cap;
    let mut timer = 0u64;
    let mut out = Vec::with_capacity(times.len());
    for &t in times {
        let t = t as u64;
        if tokens == cap {
            if t - timer >= step {
                timer = t;
            }
        } else {
            let gained = (t - timer) / step;
            if tokens + gained >= cap {
                tokens = cap;
                timer = t;
            } else {
                tokens += gained;
                timer += gained * step;
            }
        }
        if tokens > 0 {
            tokens -= 1;
            out.push(true);
        } else {
            out.push(false);
        }
    }
    Some(out)
}
