// Breaks: the cap applies to the final delay. This version caps base_ms first and never caps the product.
pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(());
    }
    let shift = attempt - 1;
    if shift >= 32 {
        return Ok(cap_ms);
    }
    Ok(base_ms.min(cap_ms).saturating_mul(1u32 << shift))
}
