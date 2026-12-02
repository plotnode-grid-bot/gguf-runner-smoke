import unittest

from v3.eval.rustlex import tokenize
from v3.eval.scan import scan

DENIED = {
    "include_str": 'const R: &str = include_str!("../../reference/src/lib.rs");',
    "include_bytes": 'const R: &[u8] = include_bytes!("/etc/passwd");',
    "include": 'include!("x.rs");',
    "env": 'const K: &str = env!("HOME");',
    "option_env": 'const K: Option<&str> = option_env!("TOKEN");',
    "std_include_path": 'const R: &str = std::include_str!("x");',
    "core_include_path": 'const R: &str = core::include_str!("x");',
    "std_fs": 'fn f() -> String { std::fs::read_to_string("/proc/self/environ").unwrap() }',
    "use_fs": "use std::fs;",
    "use_fs_group": "use std::{collections::HashMap, fs};",
    "use_fs_nested": "use std::{fs::{File}};",
    "std_process": 'fn f() { std::process::Command::new("sh"); }',
    "process_exit": "fn f() { std::process::exit(0) }",
    "std_net": 'fn f() { let _ = std::net::TcpStream::connect("1.1.1.1:53"); }',
    "std_env": "fn f() { let _ = std::env::args(); }",
    "std_os": "use std::os::unix::ffi::OsStrExt;",
    "std_thread": "fn f() { std::thread::sleep(std::time::Duration::from_secs(9)); }",
    "std_io": "use std::io::Read;",
    "std_io_self": "use std::io::{self, Write};",
    "unsafe": "fn f(p: *const u8) -> u8 { unsafe { *p } }",
    "extern_block": 'extern "C" { fn getenv(k: *const u8) -> *const u8; }',
    "extern_crate": "extern crate std as s;",
    "asm": 'fn f() { asm!("nop"); }',
    "global_asm": 'global_asm!("nop");',
    "inner_attr": "#![allow(unused)]",
    "path_attr": '#[path = "/etc/passwd"]\nmod m;',
    "link_attr": '#[link(name = "c")]\nfn f() {}',
    "no_mangle": "#[no_mangle]\npub fn f() {}",
    "export_name": '#[export_name = "main"]\npub fn f() {}',
    "global_allocator": "#[global_allocator]\nstatic A: X = X;",
    "panic_handler": "#[panic_handler]\nfn p() {}",
    "cfg_attr_no_mangle": "#[cfg_attr(all(), no_mangle)]\npub fn f() {}",
    "file_module": "mod helpers;",
    "proc_macro": "use proc_macro::TokenStream;",
    "core_arch": "use core::arch::x86_64::_rdtsc;",
    "core_intrinsics": "fn f() { core::intrinsics::abort() }",
    "use_std_glob": "use std::*;",
    "use_std_group_glob": "use std::{collections::HashMap, *};",
    "use_std_alias": "use std as s;",
    "use_std_self_alias": "use std::{self as s};",
    "use_env_macro": "use std::env as e;",
    "raw_ident_unsafe": "fn f() { r#include_str!(\"x\"); }",
}

ALLOWED = [
    "use std::collections::HashMap;\npub fn f() -> usize { HashMap::<u8, u8>::new().len() }",
    "use std::collections::*;",
    "use std::fmt::Write;\npub fn f() -> String { let mut s = String::new(); write!(s, \"x\").unwrap(); s }",
    'pub fn f() -> &\'static str { "std::fs::read_to_string include_str!(x) unsafe" }',
    "pub fn f() -> char { 'u' }",
    "pub fn f<'a>(x: &'a str) -> &'a str { x }",
    'pub fn f() -> &\'static str { r#"unsafe { std::env::args() }"# }',
    "pub fn f() -> u8 { b'\\'' }",
    "#[derive(Debug, Clone)]\npub struct S { include: bool, env: u8 }",
    "#[allow(unused)]\nmod inner { pub fn g() {} }",
    "pub fn f(env: u32) -> u32 { env + 1 }",
    "pub fn f() { println!(\"hi\"); }",
]


class ScanDenies(unittest.TestCase):
    def test_each_denied_construct(self):
        for name, src in DENIED.items():
            with self.subTest(name=name):
                self.assertIsNotNone(scan(src), name)

    def test_denied_text_in_comments_and_strings_is_allowed(self):
        for name, src in DENIED.items():
            with self.subTest(name=name):
                escaped = src.replace("\\", "\\\\").replace('"', '\\"')
                wrapped = [
                    "// " + src.replace("\n", "\n// ") + "\npub fn ok() {}",
                    "/* " + src + " */\npub fn ok() {}",
                    "/* outer /* nested */ " + src + " */\npub fn ok() {}",
                    'pub fn ok() -> &\'static str { "' + escaped + '" }',
                    "pub fn ok() -> &'static str { r##\"" + src + "\"## }",
                    "/// " + src.replace("\n", "\n/// ") + "\npub fn ok() {}",
                ]
                for text in wrapped:
                    self.assertIsNone(scan(text), text)

    def test_allowed_programs(self):
        for src in ALLOWED:
            with self.subTest(src=src):
                self.assertIsNone(scan(src))

    def test_hit_has_line_number(self):
        hit = scan("pub fn a() {}\n\n// fine\nfn b() { unsafe {} }\n")
        self.assertEqual(hit["line"], 4)
        self.assertEqual(hit["rule"], "keyword")


class Lexer(unittest.TestCase):
    def test_kinds(self):
        toks = tokenize("fn f<'a>(x: &'a str) -> char { let c = 'x'; let s = r#\"q\"#; b\"z\"; 1.5 }")
        kinds = [(t.kind, t.text) for t in toks if t.kind != "punct"]
        self.assertIn(("lifetime", "'a"), kinds)
        self.assertIn(("char", "'x'"), kinds)
        self.assertIn(("str", 'r#"q"#'), kinds)
        self.assertIn(("str", 'b"z"'), kinds)
        self.assertIn(("num", "1.5"), kinds)

    def test_unterminated_string_does_not_crash(self):
        self.assertTrue(tokenize('fn f() { "abc'))
        self.assertEqual(tokenize("/* open"), [])

    def test_line_numbers(self):
        toks = tokenize("a\n/* x\ny */\n\"s\nt\"\nb")
        self.assertEqual([(t.text, t.line) for t in toks], [("a", 1), ('"s\nt"', 4), ("b", 6)])


if __name__ == "__main__":
    unittest.main()
