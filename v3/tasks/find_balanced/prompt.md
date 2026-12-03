Write find_balanced.

It takes a text and returns Option<(usize, usize)>: the byte span of the first balanced bracketed group in the text, or None. There are three kinds of brackets: round ( ), square [ ] and curly { }. The result (start, end) holds the byte offset of the opening bracket (start) and the byte offset just after the matching closing bracket (end), so the group is text[start..end]. Offsets count bytes, not characters, so non-ASCII characters before or inside the group move them by more than one.

Scan the text from the start, one character at a time:

- Strings. A double quote '"' outside a string opens a string. Inside a string every bracket is ignored. A backslash inside a string escapes the next character, whatever it is, so \" does not end the string and \\ is one escaped backslash. The next '"' that is not escaped ends the string. Strings are recognised everywhere, also before the group starts. A backslash outside a string is an ordinary character. Other quote characters are ordinary characters.
- The first opening bracket outside a string starts the group. From there, opening brackets of any kind are pushed on a stack, and each closing bracket outside a string must match the most recent unclosed opening bracket (same kind). When the stack becomes empty again, the group is complete: return its span immediately and ignore the rest of the text.
- A closing bracket of the wrong kind, or a closing bracket that comes when no group is open (before the first opening bracket), makes the answer None.
- If the text ends while a group is still open, or while a string is still open, the answer is None. A text with no brackets outside strings gives None.

Example: "f(a, [b]) {c}" gives Some((1, 9)), the group "(a, [b])".

Example: "x = \"(\" + (y)" gives Some((10, 13)), because the first bracket is inside a string. "(]" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
