pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }

    let exponent = attempt - 1;

    if exponent >= 32 {
        return Ok(cap_ms);
    }

    let delay = if base_ms == 0 {
        if exponent >= 32 {
            cap_ms
        } else {
            0
        }
    } else {
        // Calculate base_ms * 2^exponent, saturating multiplication
        let power_of_two = 1u32.checked_shl(exponent).unwrap_or(0);
        base_ms.saturating_mul(power_of_two)
    };

    let final_delay = delay.min(cap_ms);

    Ok(final_delay)
}
