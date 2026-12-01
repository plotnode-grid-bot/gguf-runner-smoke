fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }

    let mut delay = base_ms;
    if attempt > 1 {
        let shift = attempt - 1;
        if shift < 32 {
            delay = delay.checked_mul(2).unwrap_or(cap_ms);
        } else {
            delay = cap_ms;
        }
    }

    if delay > cap_ms {
        delay = cap_ms;
    }

    Ok(delay)
}
