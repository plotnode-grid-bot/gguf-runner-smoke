Write strip_comments.

It takes source text and returns Option<String>: the text with comments removed, or None when the text is broken (see below). Scan from left to right, one place at a time.

- A double-quoted string literal starts at a '"' and ends at the next '"' that is not escaped. Inside a string a backslash escapes the next character, whatever it is, so "\"" and "\\" are both complete strings. A string may contain newlines. Everything inside a string, including the quotes, is copied unchanged, and comment markers inside a string mean nothing. Single quotes are ordinary characters.
- A line comment starts at "//" (outside a string) and runs up to, but not including, the next '\n' or the end of the text. The comment is removed. The newline itself stays.
- A block comment starts at "/*" (outside a string). It ends at the first "*/" that starts after the two opening characters, so "/*/" is not a complete comment and "/**/" is. Block comments do not nest. The whole block comment, from "/*" to "*/", is replaced by ONE space character (even when it is long and even when it spans lines).
- "//" inside a block comment and "/*" inside a line comment mean nothing.
- A lone '/' that does not start a comment is an ordinary character.
- None is returned when a string is still open at the end of the text (this includes a text that ends right after a backslash inside a string), or when a block comment is still open at the end of the text.
- Everything else is copied unchanged, including non-ASCII characters and '\r'.

Example: "a = 1; // note\nb = \"x//y\"; /* c */ d" (written with a real newline) gives Some("a = 1; \nb = \"x//y\";   d").

Example: "x /* never closed" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
