// Runner: calls the CANDIDATE on every input of a run and writes one line
// per case to the outputs file:
//
//     <index>\t<output>
//
// where output is the Debug string of the result (escaped, see common.rs),
// PANIC when the candidate panicked, or TIMEOUT when one case took longer
// than the timeout; the runner stops after a TIMEOUT line. Lines are flushed
// one by one, so a crash leaves a valid partial file.
//
// The runner workspace holds no reference and no judge code. Nothing the
// runner prints on stdout or stderr matters; the judge reads only the file.
//
// Usage: runner --mode public|hidden [--seed N] [--cases N] [--timeout-ms N]
//               --out PATH [--only INDEX]

use std::io::Write;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::mpsc;
use std::time::Duration;

include!("common.rs");

const USAGE: &str =
    "runner --mode public|hidden [--seed N] [--cases N] [--timeout-ms N] --out PATH [--only INDEX]";

fn main() {
    let args = parse_args("--out", USAGE);
    let path = match &args.file {
        Some(p) => p.clone(),
        None => usage_exit("--out is required", USAGE),
    };
    let mut out = match std::fs::File::create(&path) {
        Ok(f) => f,
        Err(e) => {
            eprintln!("runner: cannot create {path}: {e}");
            std::process::exit(3);
        }
    };
    // Silence panic messages from candidate code.
    std::panic::set_hook(Box::new(|_| {}));

    let inputs = build_inputs(&args.mode, args.seed, args.cases, args.only);
    let planned: Vec<u64> = inputs.iter().map(|(i, _)| *i).collect();

    // Cases run on a worker thread so a case that hangs can be timed out.
    let (tx, rx) = mpsc::channel::<String>();
    let spawned = std::thread::Builder::new()
        .name("cases".into())
        .stack_size(64 * 1024 * 1024)
        .spawn(move || {
            for (_, input) in inputs {
                let got = catch_unwind(AssertUnwindSafe(|| task::call_candidate(&input)))
                    .map(|s| escape_line(&s))
                    .unwrap_or_else(|_| "PANIC".to_string());
                if tx.send(got).is_err() {
                    return;
                }
            }
        });
    if spawned.is_err() {
        eprintln!("runner: could not start the worker thread");
        std::process::exit(3);
    }

    let timeout = Duration::from_millis(args.timeout_ms.max(1));
    for index in planned {
        let line = match rx.recv_timeout(timeout) {
            Ok(got) => format!("{index}\t{got}\n"),
            // A dead worker cannot happen without a panic escaping
            // catch_unwind; treat it like a hang.
            Err(_) => format!("{index}\tTIMEOUT\n"),
        };
        let stop = line.ends_with("\tTIMEOUT\n");
        if out.write_all(line.as_bytes()).and_then(|_| out.flush()).is_err() {
            std::process::exit(3);
        }
        if stop {
            // Exit at once; the candidate thread may still be running.
            std::process::exit(0);
        }
    }
    std::process::exit(0);
}
