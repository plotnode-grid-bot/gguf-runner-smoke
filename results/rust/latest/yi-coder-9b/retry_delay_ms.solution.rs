pub fn retry_delay_ms(attempt: u32, base_ms: u32, cap_ms: u32) -> Result<u32, ()> {
    if attempt == 0 {
        return Err(())
    }
    
    let mut delay = base_ms;
    let mut shift = attempt - 1;
    
    if shift >= 32 {
        return Ok(cap_ms)
    }
    
    while shift > 0 {
        if delay > cap_ms / 2 {
            return Ok(cap_ms)
        }
        
        delay = delay.wrapping_shl(1);
        shift -= 1;
    }
    
    Ok(delay)
}
