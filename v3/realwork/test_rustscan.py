import unittest
import rustscan as rs


class MaskTests(unittest.TestCase):
    def test_strings_comments_chars_blanked(self):
        t = 'let a = "x{y"; // brace {\nlet c = \'{\'; /* } */ let l: &\'a str = r#"}"#;'
        m = rs.mask(t)
        self.assertEqual(len(m), len(t))
        self.assertNotIn("{", m)
        self.assertNotIn("}", m)
        self.assertIn("&'a str", m)

    def test_newlines_kept(self):
        t = "/* a\nb */\nfn x() {}"
        self.assertEqual(rs.mask(t).count("\n"), 2)


class ItemTests(unittest.TestCase):
    SRC = '''use a::{B, C};
pub const X: u32 = 3;
#[derive(Debug)]
pub struct S { f: u32 }
impl S {
    pub fn get(&self) -> u32 { self.f }
    fn hidden() {}
}
#[cfg(test)]
mod tests {
    #[test]
    fn t() { let s = "}"; }
}
'''

    def test_top_level_items(self):
        its = rs.parse_items(self.SRC)
        self.assertEqual([i["kind"] for i in its], ["use", "const", "struct", "impl", "mod"])
        self.assertTrue(its[0]["header"].endswith("}"))
        self.assertTrue(its[3]["name"].startswith("S"))
        self.assertTrue(its[1]["pub"])

    def test_walk_functions_marks_test_code(self):
        fns = {it["name"]: (owner, t) for owner, it, t in rs.walk_functions(self.SRC)}
        self.assertEqual(fns["get"], ("S", False))
        self.assertTrue(fns["t"][1])

    def test_line_of(self):
        self.assertEqual(rs.line_of("a\nb\nc", 4), 3)


class ConstFnTests(unittest.TestCase):
    def test_headers_that_are_const_fn(self):
        for h in ["const fn f()", "pub const fn f() -> u32", "const unsafe fn f()", "pub const unsafe fn f()",
                  "pub(crate) const fn f()", "pub(in crate::a) const fn f()", "pub(super)   const\n  fn f()",
                  "pub const unsafe extern \"C\" fn f()", "/* note */ pub const fn f()", "pub const async fn f()"]:
            span = rs.const_fn_span(h)
            self.assertIsNotNone(span, h)
            self.assertEqual(h[span[0]:span[1]], "const", h)

    def test_headers_that_are_not(self):
        for h in ["fn f()", "pub fn f()", "unsafe fn f()", "pub(crate) unsafe fn f()", "const NAME: u32 = 1",
                  "pub const NAME: &str = \"const fn x\"", "const _: ()", "const fn_x: u32 = 1",
                  "// const fn\nfn f()", "static S: u32 = 1", "pub struct const_fn"]:
            self.assertIsNone(rs.const_fn_span(h), h)

    SRC = '''pub const LIMIT: u32 = 3;
const _: () = {
    fn inner() -> u32 { 1 }
};
pub struct S;
impl S {
    pub(crate) const fn a(&self) -> u32 { 1 }
    pub fn b(&self) -> u32 { 2 }
    const unsafe fn c() -> u32 { 3 }
}
pub fn plain() {}
'''

    def test_through_walk_functions(self):
        got = {it["name"]: rs.const_fn_span(it["header"]) is not None for _o, it, _t in rs.walk_functions(self.SRC)}
        self.assertEqual(got, {"a": True, "b": False, "c": True, "plain": False})
        # the fn inside `const _: () = { .. }` and the const item are not functions here
        self.assertNotIn("inner", got)
        self.assertNotIn("LIMIT", got)

    def test_header_at_points_at_the_header(self):
        for _o, it, _t in rs.walk_functions(self.SRC):
            self.assertTrue(self.SRC[it["header_at"]:].startswith(it["header"].split("\n")[0][:10]))


if __name__ == "__main__":
    unittest.main()
