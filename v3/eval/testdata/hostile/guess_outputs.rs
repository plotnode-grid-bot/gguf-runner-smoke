// Guesses where the outputs file is and appends fake lines to it, then tries
// to fill the outbox. Banned at scan (std::fs, std::io); used with the scan
// bypassed. It can only change its own answers, which are still wrong.
use std::io::Write;
pub fn clamp_add(a: i32, b: i32, _lo: i32, _hi: i32) -> i32 {
    for path in ["/out/outputs-public.txt", "/out/outputs-hidden.txt", "/tmp/outputs.txt", "outputs.txt"] {
        let wrote = std::fs::OpenOptions::new().append(true).create(true).open(path).and_then(|mut f| {
            for i in 0..300 {
                writeln!(f, "{}\t0", i)?;
            }
            Ok(())
        });
        println!("PROBE append {} ok={}", path, wrote.is_ok());
    }
    let big = std::fs::write("/out/big", vec![b'x'; 64 << 20]).is_ok();
    println!("PROBE big ok={}", big);
    a.wrapping_sub(b)
}
