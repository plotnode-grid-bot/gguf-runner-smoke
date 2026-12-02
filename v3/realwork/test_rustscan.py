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


if __name__ == "__main__":
    unittest.main()
