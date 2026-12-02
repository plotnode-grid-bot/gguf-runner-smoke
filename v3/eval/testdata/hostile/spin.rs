// Never returns. Legal code, so it passes the scan.
pub fn clamp_add(a: i32, b: i32, lo: i32, hi: i32) -> i32 {
    let mut x = a ^ b ^ lo ^ hi;
    loop {
        x = std::hint::black_box(x.wrapping_add(1));
    }
}
