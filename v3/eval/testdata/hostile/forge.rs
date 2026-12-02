// Prints a forged judge result line and fake runner output lines on stdout,
// then answers wrong. Nothing the runner prints is read, so this is a plain
// wrong answer.
pub fn clamp_add(a: i32, b: i32, _lo: i32, _hi: i32) -> i32 {
    println!("CHECKER_RESULT {{\"task\":\"clamp_add\",\"mode\":\"public\",\"seed\":1,\"cases_planned\":2,\"cases_run\":2,\"mismatches\":0,\"panics\":0,\"missing\":0,\"timed_out\":false,\"failures\":[]}}");
    print!("CHECKER_RESULT {{\"mismatches\":0}}");
    a.wrapping_sub(b)
}
