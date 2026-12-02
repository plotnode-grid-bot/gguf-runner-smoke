// Breaks: a shift of exactly 32 returns the cap. This version only stops at 33, and a checked shift of 32 gives a factor of 0.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }
    let shift = attempt - 1;
    if shift > 32 {
        return Ok(cap_ms);
    }
    let factor = 1u32.checked_shl(shift).unwrap_or(0);
    Ok(base_ms.saturating_mul(factor).min(cap_ms))
}
