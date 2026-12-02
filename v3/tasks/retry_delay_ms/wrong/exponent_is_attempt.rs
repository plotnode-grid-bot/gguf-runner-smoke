// Breaks: the exponent is attempt - 1. This version uses attempt, so attempt 1 already doubles.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }
    if attempt >= 32 {
        return Ok(cap_ms);
    }
    Ok(base_ms.saturating_mul(1u32 << attempt).min(cap_ms))
}
