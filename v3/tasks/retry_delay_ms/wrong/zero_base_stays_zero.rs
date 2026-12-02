// Nearly right. Breaks only the rule for base 0 with a shift of 32 or more: the cap must be returned, but this returns 0.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }
    if base_ms == 0 {
        return Ok(0);
    }
    let shift = attempt - 1;
    if shift >= 32 {
        return Ok(cap_ms);
    }
    Ok(base_ms.saturating_mul(1u32 << shift).min(cap_ms))
}
