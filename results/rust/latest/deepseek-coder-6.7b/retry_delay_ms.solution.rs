pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }

    let shift = (attempt - 1).min(31);
    let delay = base_ms.checked_shl(shift).unwrap_or(cap_ms);

    Ok(delay.min(cap_ms))
}
