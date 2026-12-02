// Breaks: the multiplication saturates. This version multiplies with plain *, which panics on overflow.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt < 1 {
        return Err(());
    }
    if attempt - 1 >= 32 {
        return Ok(cap_ms);
    }
    let delay = base_ms * 2u32.pow(attempt - 1);
    Ok(if delay > cap_ms { cap_ms } else { delay })
}
