pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }

    let exponent = attempt - 1;
    if exponent >= 32 {
        Ok(cap_ms)
    } else {
        let factor = 1 << exponent; // 2^(attempt-1), safe because exponent < 32
        let raw = base_ms * factor;
        if raw >= cap_ms {
            Ok(cap_ms)
        } else {
            Ok(raw)
        }
    }
}
