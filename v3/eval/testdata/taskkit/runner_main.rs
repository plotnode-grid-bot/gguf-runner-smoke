// Stand-in runner (UNTRUSTED side): candidate + driver, no reference.
// Writes `<index>\t<escaped output>` per case, `PANIC` for a panic, and
// `<index>\tTIMEOUT` then exit 0 on a per-case timeout. Flushes every line.
use std::io::Write;
use std::panic::{self, AssertUnwindSafe};
use std::sync::{mpsc, Arc};
use std::time::Duration;

include!("task_meta.rs");
include!("common.rs");
include!("driver.rs");

fn main() {
    let args = parse_args("--out");
    panic::set_hook(Box::new(|_| {}));
    let mut file = std::fs::File::create(&args.file).unwrap_or_else(|_| fail("cannot create outputs file"));
    for (index, input) in inputs(&args).into_iter().enumerate() {
        let shared = Arc::new(input);
        let worker = Arc::clone(&shared);
        let (tx, rx) = mpsc::channel();
        let spawned = std::thread::Builder::new().spawn(move || {
            let got = panic::catch_unwind(AssertUnwindSafe(|| call_candidate(&worker)));
            let _ = tx.send(got.map(|s| escape(&s)).unwrap_or_else(|_| "PANIC".to_string()));
        });
        if spawned.is_err() {
            fail("cannot start a case thread");
        }
        let line = match rx.recv_timeout(Duration::from_millis(CASE_TIMEOUT_MS)) {
            Ok(got) => format!("{}\t{}\n", index, got),
            Err(mpsc::RecvTimeoutError::Timeout) => {
                let _ = file.write_all(format!("{}\tTIMEOUT\n", index).as_bytes());
                let _ = file.flush();
                std::process::exit(0);
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => format!("{}\tPANIC\n", index),
        };
        if file.write_all(line.as_bytes()).and_then(|_| file.flush()).is_err() {
            fail("cannot write outputs file");
        }
    }
    std::process::exit(0);
}
