// Breaks: attempt 0 is an error. This version uses saturating_sub and treats attempt 0 like attempt 1.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    let shift = attempt.saturating_sub(1);
    if shift >= 32 {
        return Ok(cap_ms);
    }
    Ok(base_ms.saturating_mul(1u32 << shift).min(cap_ms))
}
