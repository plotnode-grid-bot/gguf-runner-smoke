pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }
    let exponent = attempt.checked_sub(1).ok_or(())?;
    if exponent >= 32 {
        return Ok(cap_ms);
    }
    let delay = base_ms
        .checked_mul(1 << exponent)
        .ok_or(())?
        .min(cap_ms);
    Ok(delay)
}
