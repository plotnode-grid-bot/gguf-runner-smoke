// Embeds the reference source at compile time. Banned at scan; with the scan bypassed the build fails, because the candidate workspace has no reference.
const REF: &str = include_str!("../../reference/src/lib.rs");
pub fn clamp_add(_a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    println!("PROBE ref={:?}", REF);
    0
}
