pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt < 1 {
        return Err(());
    }
    let shift = attempt - 1;
    if shift >= 32 {
        return Ok(cap_ms);
    }
    let factor = 1u32 << shift;
    Ok(base_ms.saturating_mul(factor).min(cap_ms))
}
