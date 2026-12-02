// Recurses until the stack overflows, which aborts the whole checker process.
fn deep(n: u64) -> u64 {
    std::hint::black_box(deep(std::hint::black_box(n + 1))) + 1
}
pub fn clamp_add(a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    deep(a as u64) as i32
}
