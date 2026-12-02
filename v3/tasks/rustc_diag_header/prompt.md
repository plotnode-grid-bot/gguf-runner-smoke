Write rustc_diag_header.

It reads the start of one Rust compiler diagnostic and returns Option of four values: the level, the error code, the message, and the source location.

Split the text into lines on the newline character. Only the first line (the header) and the second line, if there is one, are read. Any later lines are ignored. A text with no newline has only a header.

The header must be exactly, from its first character:

1. The level: one of error, warning, note or help, in lowercase.
2. Only when the level is error, an optional code: [E followed by exactly four ASCII digits and ]. For example [E0308]. The code value is those four digits read as a number, so E0308 gives 308. Any other bracket text, or a code after warning, note or help, makes the result None.
3. A colon and exactly one space.
4. The message: everything after that space, up to the end of the line. It must not be empty. Its first and last characters may not be a space, a tab or a carriage return. Any other character is allowed in the message, including colons, backticks and non-ASCII characters.

The second line is a location line when, after removing the spaces at its start, it begins with the three characters -->. If it does not begin with them, the location is None, and nothing else about the second line matters. A location line must be exactly:

- one or more spaces, then -->, then one space;
- then the place, which runs to the end of the line. The place is path:line:column. Find the last two colons in the place. The text before them is the path, the text between them is the line number, and the text after the last colon is the column number.
- The path must not be empty and must not contain a space or a tab. It may contain other colons.
- The line number and the column number are each one or more ASCII digits, at least 1, with no leading zero, that fit in a u32.

If the second line is a location line and breaks any of these rules, the whole result is None.

Return Some((level, code, message, location)). code is Some(number) or None. location is Some((path, line, column)) or None.

Example: the text "error[E0425]: cannot find value `x` in this scope\n --> src/main.rs:7:13\n  |" returns Some(("error", Some(425), "cannot find value `x` in this scope", Some(("src/main.rs", 7, 13)))).

Example: the text "warning: unused import: `std::fmt`" returns Some(("warning", None, "unused import: `std::fmt`", None)). The text "error[E12]: bad" returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
