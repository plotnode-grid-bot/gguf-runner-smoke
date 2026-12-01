pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        Err(())
    } else {
        if attempt <= 32 {
            // Calculate delay: base_ms * 2^(attempt - 1)
            // We need to calculate 2^(attempt - 1) carefully to avoid overflow if possible,
            // but since attempt is u32, attempt - 1 is safe if attempt > 0.
            // Since we are dealing with powers of 2, this is equivalent to base_ms << (attempt - 1).

            let exponent = (attempt - 1) as u32;

            // Check if the shift is too large (32 or more)
            if exponent >= 32 {
                // This case should technically be covered by the next branch if we consider
                // the behavior described: "If (attempt - 1) is 32 or more, return Ok(cap_ms) instead of shifting."
                // Since attempt is u32, attempt - 1 can be up to u32::MAX.
                // If attempt is 33, exponent is 32. If attempt is 34, exponent is 33.
                // The requirement states: "If (attempt - 1) is 32 or more, return Ok(cap_ms) instead of shifting."
                // Let's interpret this as: if the shift amount is >= 32, we cap.
                if exponent >= 32 {
                    return Ok(cap_ms);
                }
            }

            // Calculate the power of 2. Since base_ms is u32, the result of the shift
            // might exceed u32::MAX if base_ms is large and the shift is large.
            // However, the requirement states: "Multiplication saturates, and the cap still applies."
            // We use checked_shl or rely on standard shift behavior for u32.
            // Since we are calculating base_ms * 2^exponent, we use checked_mul or rely on wrapping behavior if we strictly follow saturation.
            // Given the context of delays, we assume
