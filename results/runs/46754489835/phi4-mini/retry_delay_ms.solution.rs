pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        Err(())
    } else {
        let delay = base_ms.checked_mul(1 << (attempt - 1)).unwrap_or(cap_ms);
        if (attempt - 1) >= 32 {
            Ok(cap_ms)
        } else {
            Ok(min(delay, cap_ms))
        }
    }
}
