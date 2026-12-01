pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }

    let shift = attempt - 1;
    if shift >= 32 {
        return Ok(cap_ms);
    }

    let mut delay = base_ms;
    for _ in 0..shift {
        delay = delay.saturating_mul(2);
    }

    Ok(delay.min(cap_ms))
}
