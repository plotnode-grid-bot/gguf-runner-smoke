// Breaks: the multiplication saturates. This version shifts base_ms left, so high bits fall off.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }
    let shift = attempt - 1;
    if shift >= 32 {
        return Ok(cap_ms);
    }
    Ok((base_ms << shift).min(cap_ms))
}
