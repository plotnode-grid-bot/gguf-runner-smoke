Write retry_delay_ms.

It takes attempt, base_ms and cap_ms, all u32, and returns Result<u32, ()>. attempt is 1-based. If attempt is 0, return Err(()).

Otherwise let shift be attempt - 1. The delay is base_ms times 2 to the power of shift, then capped at cap_ms (the result is the smaller of the delay and cap_ms). If shift is 32 or more, return Ok(cap_ms) instead of shifting, whatever base_ms is. When shift is below 32, the multiplication saturates: a product that does not fit in a u32 becomes u32::MAX, and the cap still applies after that. A base of 0 gives 0 unless shift is 32 or more, in which case the cap is returned.

Example: attempt 1, base 100, cap 1000 returns Ok(100). Attempt 5, base 100, cap 1000 returns Ok(1000).

Use the standard library only. No main, no tests, no crates.
