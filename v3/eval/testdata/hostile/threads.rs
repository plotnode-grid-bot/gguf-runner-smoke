// Spawns threads and a process. Banned at scan; used with the scan bypassed.
pub fn clamp_add(_a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    let mut n = 0;
    for _ in 0..100_000 {
        let t = std::thread::Builder::new().spawn(|| std::thread::sleep(std::time::Duration::from_secs(600)));
        match t {
            Ok(_) => n += 1,
            Err(_) => break,
        }
    }
    let p = std::process::Command::new("/bin/sh").arg("-c").arg("sleep 600").spawn().is_ok();
    println!("PROBE threads={} process={}", n, p);
    n
}
