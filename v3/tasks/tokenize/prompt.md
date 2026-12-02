Write tokenize.

It takes a line of source text and returns Result<Vec<String>, usize>. On success the vector holds one string per token, in order. On failure the usize is the byte offset in the input where the error is (0 is the first byte).

Scan from left to right. At each position, look at the next character:

- A space character is skipped. Space is the only separator. Tabs, newlines and other whitespace are errors.
- An ASCII digit starts a number. Take the longest run of ASCII digits. The token is "num:" followed by the digits, for example "num:42". The number is an error when the run has more than one digit and starts with 0 (so 0 is fine and 07 is not), when its value is greater than 65535, or when the character right after the run is an ASCII letter or an underscore (so 12ab is an error, not two tokens). Runs can be very long; do not overflow. For all of these number errors, the offset is where the run starts.
- An ASCII letter or an underscore starts a word. Take the longest run of ASCII letters, ASCII digits and underscores. If the word is exactly let, fn or return, the token is "key:" followed by the word. Any other word gives "name:" followed by the word. Keywords are case-sensitive: Let and FN are names.
- Otherwise, first try the two-character operators == != <= >= ->. If the next two characters are one of them, the token is "op:" followed by both characters. If not, each of the single characters + - * / < > = ( ) { } ; , gives "op:" followed by that character.
- Any other character is an error at its offset. That includes a ! that is not followed by =, a tab, a newline, a dot, and every non-ASCII character.

Stop at the first error from the left. Empty input, or input with only spaces, gives Ok of an empty vector.

Example: "let x1 = 42;" gives Ok(["key:let", "name:x1", "op:=", "num:42", "op:;"]).

Example: "a>=b" gives Ok(["name:a", "op:>=", "name:b"]). "x = 07" gives Err(4).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
