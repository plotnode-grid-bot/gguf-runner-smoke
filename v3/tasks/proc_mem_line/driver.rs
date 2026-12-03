pub type Input = (String,);

#[cfg(feature = "runner")]
pub fn call_candidate(i: &Input) -> String {
    format!("{:?}", candidate::proc_mem_line(&i.0))
}

#[cfg(feature = "judge")]
pub fn call_reference(i: &Input) -> String {
    format!("{:?}", reference::proc_mem_line(&i.0))
}

pub fn show(i: &Input) -> String {
    format!("proc_mem_line({:?})", i.0)
}

fn s(t: &str) -> Input {
    (t.to_string(),)
}

pub fn public_examples() -> Vec<Input> {
    vec![s("MemFree:    8191 kB"), s("Threads:\t12"), s("State:\tS (sleeping)")]
}

pub fn edge_cases() -> Vec<Input> {
    vec![
        // Real lines from results/lab/*/*/raw/probe/meminfo.txt.
        s("PageTables:         6896 kB"),
        s("ShmemPmdMapped:        0 kB"),
        s("Percpu:             1888 kB"),
        s("SUnreclaim:        87624 kB"),
        s("SwapFree:              0 kB"),
        s("DirectMap1G:    14680064 kB"),
        s("DirectMap1G:    10485760 kB"),
        s("SUnreclaim:        93280 kB"),
        s("Percpu:             2304 kB"),
        s("VmallocUsed:       21304 kB"),
        s("Unevictable:       45820 kB"),
        s("Buffers:           51352 kB"),
        s("PageTables:         6664 kB"),
        s("Inactive:        3863192 kB"),
        s("CmaTotal:              0 kB"),
        s("Buffers:           40896 kB"),
        s("Active(anon):     284184 kB"),
        s("Active(anon):     290652 kB"),
        s("Active(anon):     311168 kB"),
        s("Active(anon):     549496 kB"),
        // Lines from the repo fixture lab/fixtures/proc-status.txt (a /proc/<pid>/status sample).
        s("Name:\tllama-cli"),
        s("Umask:\t0022"),
        s("State:\tR (running)"),
        s("Tgid:\t4242"),
        s("Pid:\t4242"),
        s("VmPeak:\t 7523456 kB"),
        s("VmSize:\t 7401234 kB"),
        s("VmLck:\t       0 kB"),
        s("VmPin:\t       0 kB"),
        s("VmHWM:\t 5890124 kB"),
        s("VmRSS:\t 5712344 kB"),
        s("RssAnon:\t  610232 kB"),
        s("RssFile:\t 5099112 kB"),
        s("RssShmem:\t    3000 kB"),
        s("VmData:\t  901234 kB"),
        s("VmSwap:\t       0 kB"),
        s("Threads:\t6"),
        s(""),
        s(":"),
        s(": 5"),
        s("X: 0"),
        s("X:0"),
        s("X:\t\t 0 kB"),
        s("X: 0 kB "),
        s("X: 0 kB\r"),
        s("X: 0\r"),
        s("X: 0  kB"),
        s("X: 0kB"),
        s("X: 0 KB"),
        s("X: 0 kb"),
        s("X: 0 mB"),
        s("X: 00"),
        s("X: 007 kB"),
        s("X: +7 kB"),
        s("X: -7"),
        s("X: 7 7"),
        s("Uid:\t1000\t1000\t1000\t1000"),
        s("Cpus_allowed_list:\t0-3"),
        s("SigQ:\t0/63000"),
        s("X: 18014398509481983 kB"),
        s("X: 18014398509481984 kB"),
        s("X: 18446744073709551615"),
        s("X: 18446744073709551616"),
        s("X: 18446744073709551615 kB"),
        s("Active(anon): 1 kB"),
        s("Active(Anon): 1 kB"),
        s("Active (anon): 1 kB"),
        s("Active(): 1 kB"),
        s("A(b)c: 1 kB"),
        s("Active(anon)(x): 1 kB"),
        s("Active(an on): 1 kB"),
        s("(anon): 1 kB"),
        s("_x: 1"),
        s("4k: 1"),
        s("Direct-Map: 1"),
        s("Vm HWM: 1 kB"),
        s(" VmHWM: 1 kB"),
        s("VmHWM : 1 kB"),
        s("VmHWM:: 1 kB"),
        s("VmHWM: 1 kB: 2"),
        s("Vmé: 1"),
        s("VmHWM:\u{a0}1 kB"),
        s("VmHWM: \u{663} kB"),
    ]
}

const NAMES: &[&str] = &[
    "MemTotal", "MemAvailable", "VmHWM", "VmRSS", "RssAnon", "RssFile", "VmSwap", "Threads", "HugePages_Total",
    "Active(anon)", "Inactive(file)", "DirectMap4k", "DirectMap1G", "Hugepagesize", "x",
];
const BAD_NAMES: &[&str] = &[
    "Active(Anon)", "Active (anon)", "Active()", "A(b)c", "(anon)", "_x", "4k", "Direct-Map", "Vm HWM", " VmHWM",
    "VmHWM ", "Vm\tHWM", "Active(anon)(x)", "Active(an on)", "Vmé", "",
];

fn number(rng: &mut Rng, kb: bool) -> String {
    match rng.below(7) {
        0 => "0".to_string(),
        1 if kb => (18014398509481983 + rng.below(3)).to_string(),
        1 => "18446744073709551615".to_string(),
        2 => "18446744073709551616".to_string(),
        3 => (rng.next_u64() >> rng.below(64)).to_string(),
        _ => rng.below(20000000).to_string(),
    }
}

pub fn random_case(rng: &mut Rng) -> Input {
    let defect = if rng.chance(1, 2) { rng.below(8) } else { 99 };
    let kb = rng.chance(2, 3);
    let mut t = if defect == 0 { rng.pick(BAD_NAMES).to_string() } else { rng.pick(NAMES).to_string() };
    t.push_str(if defect == 1 { *rng.pick(&[" :", "::", ";", ""]) } else { ":" });
    if defect == 2 {
        t.push_str(rng.pick(&["", "\u{a0}", "\r", "\n"]));
    } else {
        for _ in 0..1 + rng.below(9) {
            t.push(*rng.pick(&[' ', ' ', ' ', '\t']));
        }
    }
    t.push_str(&if defect == 3 {
        rng.pick(&["00", "007", "+7", "-7", "", "7 7", "0-3", "0/63000", "R (running)", "1.5", "0x10", "1_000"]).to_string()
    } else {
        number(rng, kb)
    });
    if kb {
        t.push_str(if defect == 4 { *rng.pick(&["  kB", "kB", " KB", " kb", " k", " mB", " kB kB", "\tkB"]) } else { " kB" });
    }
    if defect == 5 {
        t.push_str(rng.pick(&[" ", "\t", "\r", "\n", " x", ":"]));
    }
    if defect == 6 {
        t.insert(0, *rng.pick(&[' ', '\t', '#']));
    }
    (t,)
}
