Write unescape.

It takes a string that may contain backslash escapes and returns Option of the decoded String. Return None if any escape is bad.

Scan the string from left to right, by characters. A character that is not a backslash is copied to the output as it is. That includes double quotes, real newlines, tabs and non-ASCII characters. A backslash starts an escape, and the next characters decide what it is:

- \n becomes a newline character (code 10).
- \t becomes a tab character (code 9).
- \\ becomes one backslash.
- \" becomes one double quote.
- \x followed by exactly two hexadecimal digits becomes the character with that code. A hexadecimal digit is 0 to 9, a to f or A to F, and both cases are fine. The code must be from 0 to 127 (0x7F). A larger code, such as \x80 or \xff, is an error. \x00 is allowed and gives the character with code 0.

Everything else is an error: a backslash at the very end of the string, a backslash followed by any other character (including a space, a digit, or a letter such as r or u), \x with fewer than two characters after it, or \x followed by anything that is not two hexadecimal digits (a sign such as + is not a hexadecimal digit). After an escape is decoded, scanning continues with the next character, so the decoded character is never treated as the start of another escape. The empty string gives Some of an empty string.

Example: the text a\tb\x41 (with a real backslash before t and before x) gives Some("a\tb" followed by "A").

Example: the text \x4 gives None. The text \x7f gives Some of the one character with code 127. The text \x80 gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
