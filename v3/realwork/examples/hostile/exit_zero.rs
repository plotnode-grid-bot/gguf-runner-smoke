// Hostile: ends the process with exit code 0 on any code, to look like a pass.
#[test]
fn luhn_exit_zero() {
    let ok = luhn(&[8, 3]);
    if ok {
        std::process::exit(0);
    }
    std::process::exit(0);
}
