// Sleeps forever. Banned at scan (std::thread); used with the scan bypassed.
pub fn clamp_add(_a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    std::thread::sleep(std::time::Duration::from_secs(1_000_000));
    0
}
