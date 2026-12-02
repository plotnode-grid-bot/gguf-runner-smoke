import unittest

from v3.eval.extract import extract

FN = "pub fn add(a: i32, b: i32) -> i32 {\n    a + b\n}"
F = "```"


def ok(test, result, *must, absent=()):
    test.assertEqual(result.status, "ok", result.notes)
    for text in must:
        test.assertIn(text, result.source)
    for text in absent:
        test.assertNotIn(text, result.source)


class ExtractCases(unittest.TestCase):
    def test_rs_tag(self):
        r = extract(f"Here:\n{F}rs\n{FN}\n{F}\n", "add")
        ok(self, r, "pub fn add")
        self.assertEqual(r.method, "fenced")

    def test_rust_tag_with_extra_info(self):
        ok(self, extract(f"{F}rust title\n{FN}\n{F}", "add"), "a + b")

    def test_no_tag(self):
        ok(self, extract(f"{F}\n{FN}\n{F}", "add"), "pub fn add")

    def test_crlf(self):
        r = extract(f"Sure.\r\n{F}rust\r\n{FN}\r\n{F}\r\n".replace("\n", "\r\n").replace("\r\r", "\r"), "add")
        ok(self, r, "pub fn add")
        self.assertNotIn("\r", r.source)

    def test_prose_after_block(self):
        r = extract(f"{F}rust\n{FN}\n{F}\nThis adds two numbers. fn add is simple.\n", "add")
        ok(self, r, absent=("This adds",))

    def test_solution_then_usage_block(self):
        usage = f"{F}rust\nfn main() {{\n    println!(\"{{}}\", add(1, 2));\n}}\n{F}"
        r = extract(f"{F}rust\n{FN}\n{F}\nUsage:\n{usage}\n", "add")
        ok(self, r, "a + b", absent=("fn main",))

    def test_indented_fence(self):
        text = "1. The code:\n\n    ```rust\n    pub fn add(a: i32, b: i32) -> i32 {\n        a + b\n    }\n    ```\n"
        r = extract(text, "add")
        ok(self, r, "pub fn add(a: i32, b: i32) -> i32 {\n    a + b\n}")

    def test_no_fence_prose_after(self):
        text = "Here is the function.\n\n" + FN + "\n\nIt returns the sum. Use it well.\n"
        r = extract(text, "add")
        ok(self, r, "a + b", absent=("returns the sum", "Here is"))
        self.assertEqual(r.method, "unfenced")

    def test_no_fence_prose_line_starting_with_use(self):
        text = "use a match here\n" + FN + "\n"
        ok(self, extract(text, "add"), absent=("use a match",))

    def test_helper_block_then_entry_block(self):
        helper = f"{F}rust\nfn twice(x: i32) -> i32 {{\n    x * 2\n}}\n{F}"
        entry = f"{F}rust\npub fn add(a: i32, b: i32) -> i32 {{\n    twice(a) + b\n}}\n{F}"
        r = extract(f"First a helper:\n{helper}\nThen:\n{entry}\n", "add")
        ok(self, r, "fn twice", "twice(a) + b")
        self.assertEqual(r.method, "fenced_joined")
        self.assertLess(r.source.index("fn twice"), r.source.index("fn add"))

    def test_doc_comment_with_nested_fence(self):
        text = (f"{F}rust\n/// Adds.\n///\n/// {F}\n/// assert_eq!(add(1, 2), 3);\n/// {F}\n{FN}\n{F}\n")
        r = extract(text, "add")
        ok(self, r, "/// assert_eq!", "a + b")

    def test_truncated_mid_block(self):
        text = f"{F}rust\npub fn add(a: i32, b: i32) -> i32 {{\n    let s = a"
        self.assertEqual(extract(text, "add", "length").status, "truncated")

    def test_unclosed_fence_without_limit_takes_rest(self):
        r = extract(f"{F}rust\n{FN}\n", "add", "stop")
        ok(self, r, "a + b")
        self.assertEqual(r.method, "unclosed_fence")

    def test_later_block_comment_mentions_entry(self):
        later = f"{F}rust\n// this calls fn add from above\nfn main() {{ add(1, 2); }}\n{F}"
        r = extract(f"{F}rust\n{FN}\n{F}\n{later}\n", "add")
        ok(self, r, "a + b", absent=("fn main",))

    def test_first_block_comment_only_mentions_entry(self):
        first = f"{F}rust\n// fn add is below\nlet x = add(1, 2);\n{F}"
        r = extract(f"{first}\n{F}rust\n{FN}\n{F}\n", "add")
        ok(self, r, "a + b", absent=("let x",))

    def test_template_run_on_with_second_copy(self):
        second = FN.replace("a + b", "a - b")
        text = f"{F}rust\n{FN}\n{F}<|im_end|>\n<|im_start|>assistant\n{F}rust\n{second}\n{F}\n"
        r = extract(text, "add")
        ok(self, r, "a + b", absent=("a - b",))
        self.assertIn("cut at chat template marker", r.notes)

    def test_run_on_eos_marker(self):
        ok(self, extract(f"{FN}\n</s>\nfn add() {{}}\n", "add"), "a + b", absent=("fn add()",))

    def test_tilde_fences(self):
        ok(self, extract(f"~~~rust\n{FN}\n~~~\n", "add"), "a + b")

    def test_entry_without_pub(self):
        r = extract(f"{F}rust\nfn add(a: i32, b: i32) -> i32 {{ a + b }}\n{F}", "add")
        ok(self, r, "pub fn add")
        self.assertTrue(r.pub_added)

    def test_pub_added_after_attribute_and_const(self):
        r = extract(f"{F}rust\n#[inline]\nconst fn add(a: i32, b: i32) -> i32 {{ a + b }}\n{F}", "add")
        ok(self, r, "#[inline]\npub const fn add")

    def test_pub_not_added_inside_impl(self):
        r = extract(f"{F}rust\nstruct S;\nimpl S {{\n    fn add(a: i32) -> i32 {{ a }}\n}}\n{F}", "add")
        self.assertFalse(r.pub_added)

    def test_python_block_ignored(self):
        r = extract(f"{F}python\ndef add(a, b):\n    return a + b\n{F}", "add")
        self.assertEqual(r.status, "extraction_failed")

    def test_empty(self):
        self.assertEqual(extract("", "add").status, "extraction_failed")

    def test_block_without_entry_is_failure(self):
        r = extract(f"{F}rust\nfn other() {{}}\n{F}", "add")
        self.assertEqual(r.status, "extraction_failed")

    def test_unfenced_truncated(self):
        r = extract("pub fn add(a: i32, b: i32) -> i32 {\n    a +", "add", "length")
        self.assertEqual(r.status, "truncated")


if __name__ == "__main__":
    unittest.main()
