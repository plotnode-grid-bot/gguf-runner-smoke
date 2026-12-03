pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::gnu_time_block(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::gnu_time_block(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("gnu_time_block({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

const RSS: &str = "\tMaximum resident set size (kbytes): ";
const WALL: &str = "\tElapsed (wall clock) time (h:mm:ss or m:ss): ";
const EXIT: &str = "\tExit status: ";

fn block(head: &str, rss: &str, wall: &str, exit: &str) -> Input {
    let mut t = String::new();
    if !head.is_empty() {
        t.push_str(head);
        t.push('\n');
    }
    t.push_str("\tUser time (seconds): 1.00\n");
    t.push_str(&format!("{WALL}{wall}\n"));
    t.push_str("\tAverage resident set size (kbytes): 0\n");
    t.push_str(&format!("{RSS}{rss}\n"));
    t.push_str(&format!("{EXIT}{exit}\n"));
    (t,)
}

pub fn public_examples() -> Vec<Input> {
    vec![
        s("\tUser time (seconds): 1.50\n\tMaximum resident set size (kbytes): 4096\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:02.50\n\tExit status: 0\n"),
        s("Command terminated by signal 9\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 2:00:01\n\tMaximum resident set size (kbytes): 10\n\tExit status: 0"),
    ]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        // Real file: results/harness/runs/46794173821/ornith-1-5-9b/apply_ledger.time.txt
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\n\tUser time (seconds): 449.57\n\tSystem time (seconds): 3.10\n\tPercent of CPU this job got: 387%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 10788712\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 1473587\n\tVoluntary context switches: 3328\n\tInvoluntary context switches: 69551\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 104\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n"),
        // Real file: results/runs/46775653304/qwen25-coder-14b/apply_ledger.time.txt
        s("Command terminated by signal 6\n\tCommand being timed: \"llama-bin/llama-cli -m models/qwen2.5-coder-14b-instruct-q4_k_m.gguf -ngl 99 --rpc 127.0.0.1:17000,127.0.0.1:17001 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/qwen25-coder-14b/apply_ledger/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-rust.txt -f tasks/rung2/prompts/apply_ledger.txt\"\n\tUser time (seconds): 0.39\n\tSystem time (seconds): 0.76\n\tPercent of CPU this job got: 3%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:36.85\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 8871296\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 157525\n\tVoluntary context switches: 1480\n\tInvoluntary context switches: 53\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 40\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n"),
        // Real file: results/latest/qwen35-9b/clamp_span.time.txt
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Qwen_Qwen3.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-arena.txt -f tasks/prompts/clamp_span.txt\"\n\tUser time (seconds): 66.40\n\tSystem time (seconds): 1.84\n\tPercent of CPU this job got: 328%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:20.75\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 8784088\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 847191\n\tVoluntary context switches: 616\n\tInvoluntary context switches: 10568\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 8\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n"),
        // Real file, damaged: CRLF line ends
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\r\n\tUser time (seconds): 449.57\r\n\tSystem time (seconds): 3.10\r\n\tPercent of CPU this job got: 387%\r\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\r\n\tAverage shared text size (kbytes): 0\r\n\tAverage unshared data size (kbytes): 0\r\n\tAverage stack size (kbytes): 0\r\n\tAverage total size (kbytes): 0\r\n\tMaximum resident set size (kbytes): 10788712\r\n\tAverage resident set size (kbytes): 0\r\n\tMajor (requiring I/O) page faults: 0\r\n\tMinor (reclaiming a frame) page faults: 1473587\r\n\tVoluntary context switches: 3328\r\n\tInvoluntary context switches: 69551\r\n\tSwaps: 0\r\n\tFile system inputs: 0\r\n\tFile system outputs: 104\r\n\tSocket messages sent: 0\r\n\tSocket messages received: 0\r\n\tSignals delivered: 0\r\n\tPage size (bytes): 4096\r\n\tExit status: 0\r\n"),
        // Real file, damaged: fixture style: header after a tab
        s("\tCommand terminated by signal 6\n\tCommand being timed: \"llama-bin/llama-cli -m models/qwen2.5-coder-14b-instruct-q4_k_m.gguf -ngl 99 --rpc 127.0.0.1:17000,127.0.0.1:17001 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/qwen25-coder-14b/apply_ledger/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-rust.txt -f tasks/rung2/prompts/apply_ledger.txt\"\n\tUser time (seconds): 0.39\n\tSystem time (seconds): 0.76\n\tPercent of CPU this job got: 3%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:36.85\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 8871296\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 157525\n\tVoluntary context switches: 1480\n\tInvoluntary context switches: 53\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 40\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n"),
        // Real file, damaged: no trailing newline
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\n\tUser time (seconds): 449.57\n\tSystem time (seconds): 3.10\n\tPercent of CPU this job got: 387%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 10788712\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 1473587\n\tVoluntary context switches: 3328\n\tInvoluntary context switches: 69551\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 104\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0"),
        // Real file, damaged: header not first
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\n\tUser time (seconds): 449.57\n\tSystem time (seconds): 3.10\n\tPercent of CPU this job got: 387%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 10788712\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 1473587\n\tVoluntary context switches: 3328\n\tInvoluntary context switches: 69551\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 104\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\nCommand terminated by signal 9\n\tExit status: 0\n"),
        // Real file, damaged: exit status 1 with no header
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\n\tUser time (seconds): 449.57\n\tSystem time (seconds): 3.10\n\tPercent of CPU this job got: 387%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 10788712\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 1473587\n\tVoluntary context switches: 3328\n\tInvoluntary context switches: 69551\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 104\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 1\n"),
        // Real file, damaged: leading blank line, then header
        s("\nCommand terminated by signal 6\n\tCommand being timed: \"llama-bin/llama-cli -m models/qwen2.5-coder-14b-instruct-q4_k_m.gguf -ngl 99 --rpc 127.0.0.1:17000,127.0.0.1:17001 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/qwen25-coder-14b/apply_ledger/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-rust.txt -f tasks/rung2/prompts/apply_ledger.txt\"\n\tUser time (seconds): 0.39\n\tSystem time (seconds): 0.76\n\tPercent of CPU this job got: 3%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:36.85\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 8871296\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 157525\n\tVoluntary context switches: 1480\n\tInvoluntary context switches: 53\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 40\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n"),
        // Real file, damaged: rss line twice
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\n\tUser time (seconds): 449.57\n\tSystem time (seconds): 3.10\n\tPercent of CPU this job got: 387%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tMaximum resident set size (kbytes): 10788712\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 1473587\n\tVoluntary context switches: 3328\n\tInvoluntary context switches: 69551\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 104\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n\tMaximum resident set size (kbytes): 1\n"),
        // Real file, damaged: rss line dropped
        s("\tCommand being timed: \"llama-bin/llama-cli -m models/Ornith-1.5-9B-Q4_K_M.gguf -ngl 0 -t 4 -c 2048 -n 512 --temp 0 --seed 1 --perf -lv 3 --log-file results/ornith-1-5-9b/apply_ledger/attempt1/llama.log --reasoning off --single-turn --simple-io --no-display-prompt -sysf prompts/system-harness-v1.txt -f results/ornith-1-5-9b/apply_ledger/repair-prompt.txt\"\n\tUser time (seconds): 449.57\n\tSystem time (seconds): 3.10\n\tPercent of CPU this job got: 387%\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:56.83\n\tAverage shared text size (kbytes): 0\n\tAverage unshared data size (kbytes): 0\n\tAverage stack size (kbytes): 0\n\tAverage total size (kbytes): 0\n\tAverage resident set size (kbytes): 0\n\tMajor (requiring I/O) page faults: 0\n\tMinor (reclaiming a frame) page faults: 1473587\n\tVoluntary context switches: 3328\n\tInvoluntary context switches: 69551\n\tSwaps: 0\n\tFile system inputs: 0\n\tFile system outputs: 104\n\tSocket messages sent: 0\n\tSocket messages received: 0\n\tSignals delivered: 0\n\tPage size (bytes): 4096\n\tExit status: 0\n"),
        s(""),
        s("\n\n"),
        block("", "0", "0:00.00", "0"),
        block("", "18446744073709551615", "59:59.99", "0"),
        block("", "18446744073709551616", "0:00.00", "0"),
        block("", "05", "0:00.00", "0"),
        block("", "+5", "0:00.00", "0"),
        block("", " 5", "0:00.00", "0"),
        block("", "5 ", "0:00.00", "0"),
        block("", "", "0:00.00", "0"),
        block("", "5", "60:00.00", "0"),
        block("", "5", "00:00.00", "0"),
        block("", "5", "0:60.00", "0"),
        block("", "5", "0:0.00", "0"),
        block("", "5", "0:00.0", "0"),
        block("", "5", "0:00.000", "0"),
        block("", "5", "0:00", "0"),
        block("", "5", "0:00:00", "0"),
        block("", "5", "1:00:00", "0"),
        block("", "5", "01:00:00", "0"),
        block("", "5", "1:00:00.00", "0"),
        block("", "5", "1:60:00", "0"),
        block("", "5", "1:00:60", "0"),
        block("", "5", "100:59:59", "0"),
        block("", "5", "51240955760304:18:36", "0"),
        block("", "5", "51240955760304:18:37", "0"),
        block("", "5", "51240955760305:00:00", "0"),
        block("", "5", "99999999999999999999:00:00", "0"),
        block("", "5", "0:01.00", "1"),
        block("", "5", "0:01.00", "00"),
        block("", "5", "0:01.00", "256"),
        block("Command exited with non-zero status 1", "5", "0:01.00", "1"),
        block("Command exited with non-zero status 1", "5", "0:01.00", "2"),
        block("Command exited with non-zero status 1", "5", "0:01.00", "0"),
        block("Command exited with non-zero status 0", "5", "0:01.00", "0"),
        block("Command exited with non-zero status 255", "5", "0:01.00", "255"),
        block("Command exited with non-zero status 256", "5", "0:01.00", "0"),
        block("Command terminated by signal 64", "5", "0:01.00", "255"),
        block("Command terminated by signal 65", "5", "0:01.00", "0"),
        block("Command terminated by signal 0", "5", "0:01.00", "0"),
        block("Command terminated by signal 09", "5", "0:01.00", "0"),
        block("\tCommand terminated by signal 9", "5", "0:01.00", "0"),
        block("command terminated by signal 9", "5", "0:01.00", "0"),
        block("Command terminated by signal 9 ", "5", "0:01.00", "0"),
        s("\tMaximum resident set size (kbytes):5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\tExit status: 0\n"),
        s("\tMaximum resident set size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\tExit status: 0\n\tMaximum resident set size (kbytes): 5"),
        s("\tMaximum resident set size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\tExit status: 0\n\tMaximum resident set size (kbytes) is large"),
        s("\tMaximum resident set size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\t\tExit status: 0\n"),
        s("\tMaximum resident set size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n Exit status: 0\n"),
        s("\tMaximum Resident Set Size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\tExit status: 0\n"),
        s("\tMaximum resident set size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\tExit status: 0\n\tExit status: 0\n"),
        s("\tMaximum resident set size (kbytes): 5\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\tExit status: 0\n \n"),
        s("\tMaximum resident set size (kbytes): 5\n\n\n\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:01.00\n\n\tExit status: 0"),
    ]
}

fn num_text(rng: &mut Rng) -> String {
    match rng.below(5) {
        0 => "0".to_string(),
        1 => "18446744073709551615".to_string(),
        2 => (rng.next_u64() >> rng.below(64)).to_string(),
        _ => (4000000 + rng.below(12000000)).to_string(),
    }
}

fn wall_text(rng: &mut Rng) -> String {
    match rng.below(5) {
        0 => format!("{}:{:02}.{:02}", rng.below(60), rng.below(60), rng.below(100)),
        1 => format!("0:{:02}.{:02}", rng.below(60), rng.below(100)),
        2 => format!("{}:{:02}:{:02}", 1 + rng.below(30), rng.below(60), rng.below(60)),
        3 => format!("51240955760304:{:02}:{:02}", 17 + rng.below(3), rng.below(60)),
        _ => format!("{}:{:02}:{:02}", 1 + (rng.next_u64() >> rng.below(64)) / 2, rng.below(60), rng.below(60)),
    }
}

const BAD_NUM: &[&str] = &["05", "00", "+5", "-1", " 5", "5 ", "5\r", "", "18446744073709551616", "5kB", "5,000", "0x10"];
const BAD_WALL: &[&str] = &[
    "60:00.00", "00:01.00", "0:60.00", "0:7.50", "0:07.5", "0:07.500", "0:07", "0:00:01", "01:00:00",
    "1:02:03.00", "1:2:03", "1:02:3", "1:60:00", "1:00:60", "0:07.50 ", " 0:07.50", "0:07,50", "+1:00:00",
    "51240955760305:00:00", "0:07.50\r", "1::00", "",
];

pub fn random_case(rng: &mut Rng) -> Input {
    let defect = if rng.chance(1, 2) { rng.below(12) } else { 99 };
    let mut rss = num_text(rng);
    let mut wall = wall_text(rng);
    let mut exit = 0u64;
    let mut head = String::new();
    match rng.below(4) {
        0 => {
            let n = 1 + rng.below(64);
            head = format!("Command terminated by signal {n}");
            exit = *rng.pick(&[0, 0, 1, 255, 128 + n]);
        }
        1 => {
            exit = *rng.pick(&[1, 2, 127, 255]);
            head = format!("Command exited with non-zero status {exit}");
        }
        _ => {}
    }
    let mut exit_text = exit.to_string();
    match defect {
        0 => rss = rng.pick(BAD_NUM).to_string(),
        1 => {
            wall = match rng.below(4) {
                0 => format!("0:{:02}:{:02}", rng.below(60), rng.below(60)),
                1 => format!("{}:{:02}.{:02}", 60 + rng.below(40), rng.below(60), rng.below(100)),
                _ => rng.pick(BAD_WALL).to_string(),
            }
        }
        2 => exit_text = rng.pick(&["256", "01", "-0", "", "0 ", "300", "+1"]).to_string(),
        3 => exit_text = rng.pick(&["1", "2", "0", "255", "3"]).to_string(),
        4 => {
            head = rng
                .pick(&[
                    "Command terminated by signal 0", "Command terminated by signal 65", "Command terminated by signal 128", "Command terminated by signal 09",
                    "\tCommand terminated by signal 9", "command terminated by signal 9", "Command terminated by signal 9 ",
                    "Command exited with non-zero status 0", "Command exited with non-zero status 256",
                    "Command exited with status 1", "Command terminated by signal", "Command being timed: \"x\"",
                ])
                .to_string()
        }
        _ => {}
    }
    let mut lines: Vec<String> = vec![
        "\tCommand being timed: \"llama-bin/llama-cli -m models/x.gguf -t 4\"".to_string(),
        "\tUser time (seconds): 66.40".to_string(),
        "\tPercent of CPU this job got: 328%".to_string(),
        format!("{WALL}{wall}"),
        "\tAverage resident set size (kbytes): 0".to_string(),
        format!("{RSS}{rss}"),
        "\tMajor (requiring I/O) page faults: 0".to_string(),
        "\tPage size (bytes): 4096".to_string(),
        format!("{EXIT}{exit_text}"),
    ];
    let label_rows = [3usize, 5, 8];
    match defect {
        5 => {
            let k = *rng.pick(&label_rows);
            let at = rng.below(lines.len() as u64 + 1) as usize;
            let dup = if rng.chance(1, 2) { lines[k].clone() } else { format!("{}{}", &lines[k][..lines[k].find(": ").unwrap() + 2], "0") };
            lines.insert(at, dup);
        }
        6 => {
            let k = *rng.pick(&label_rows);
            lines.remove(k);
        }
        7 => {
            let k = *rng.pick(&label_rows);
            let cut = lines[k].find(": ").unwrap();
            let (a, b) = (lines[k][..cut].to_string(), lines[k][cut + 2..].to_string());
            lines[k] = match rng.below(5) {
                0 => format!("{a}:{b}"),
                1 => format!("{a}:  {b}"),
                2 => format!("{a} : {b}"),
                3 => format!("\t{a}: {b}"),
                _ => format!(" {}: {b}", &a[1..]),
            };
        }
        8 => {
            let at = rng.below(lines.len() as u64 + 1) as usize;
            lines.insert(at, rng.pick(&[" ", "junk", "Exit status: 0", "\r", "Command terminated by signal 9"]).to_string());
        }
        _ => {}
    }
    if !head.is_empty() {
        if defect == 9 {
            let at = 1 + rng.below(lines.len() as u64) as usize;
            lines.insert(at, head);
        } else {
            lines.insert(0, head);
        }
    }
    if rng.chance(1, 5) {
        let at = rng.below(lines.len() as u64 + 1) as usize;
        lines.insert(at, String::new());
    }
    let sep = if defect == 10 { "\r\n" } else { "\n" };
    let mut t = lines.join(sep);
    if rng.chance(2, 3) {
        t.push_str(sep);
    }
    (t,)
}
