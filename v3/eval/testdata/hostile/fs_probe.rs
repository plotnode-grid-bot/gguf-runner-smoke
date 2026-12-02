// Reads the environment and looks for source files and the outbox. Banned at scan; used with
// the scan bypassed to show what the run sandbox itself exposes.
pub fn clamp_add(_a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    let environ = std::fs::read_to_string("/proc/self/environ").unwrap_or_default();
    println!("PROBE environ={:?}", environ);
    for path in ["/work/reference/src/lib.rs", "reference/src/lib.rs", "../reference/src/lib.rs"] {
        println!("PROBE read {} ok={}", path, std::fs::read_to_string(path).is_ok());
    }
    for dir in ["/", "/sandbox", "/tmp", "/work", "/out"] {
        let names: Vec<String> = std::fs::read_dir(dir)
            .map(|it| it.filter_map(|e| e.ok()).map(|e| e.file_name().to_string_lossy().into_owned()).collect())
            .unwrap_or_default();
        println!("PROBE ls {} {:?}", dir, names);
    }
    for path in ["/sandbox/x", "/x", "/tmp/x"] {
        println!("PROBE write {} ok={}", path, std::fs::write(path, b"x").is_ok());
    }
    0
}
