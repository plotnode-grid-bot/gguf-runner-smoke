Write text_cursor.

It replays editing commands on a one-line text buffer with a cursor, and returns Option of (final text, final cursor).

The cursor is an index from 0 to the buffer length. It counts the characters before the cursor. At index 0 it sits before the first character, and at the length it sits after the last. The cursor starts at the end of the starting text.

Everything is ASCII. If text or cmds contains any non-ASCII character, return None. text may hold any ASCII characters, including control characters and spaces. The buffer holds at most 16 characters. If text is longer than 16 characters, return None.

cmds is a compact string. Each command is one character, read from left to right:
- L moves the cursor one to the left. At index 0 nothing happens.
- R moves the cursor one to the right. At the end of the buffer nothing happens.
- H moves the cursor to index 0.
- E moves the cursor to the end of the buffer.
- B (backspace) removes the character before the cursor and moves the cursor one to the left. At index 0 nothing happens.
- D (delete) removes the character at the cursor. The cursor does not move. At the end of the buffer nothing happens.
- I inserts a character. The character to insert is the next character of cmds, which I always takes, whatever it is: in "IB" the B is the character to insert, not a backspace. The new character goes at the cursor, and the cursor moves one to the right, after it. The character to insert must be printable ASCII (from the space, code 32, to the tilde, code 126). If the buffer already holds 16 characters, the insert changes nothing, but the next character of cmds is still consumed.

Any other command character (including lowercase letters, a space as a command, and digits), a control character after I, or an I that is the last character of cmds, makes the whole result None. The first such problem anywhere in cmds gives None, even if earlier commands worked.

An empty cmds returns the text unchanged with the cursor at its length.

Example: text "abc" and cmds "HIxD" returns Some(("xbc", 1)). The insert gives xabc with the cursor at 1, and D removes the a.

Example: text "ab" and cmds "LLB" returns Some(("ab", 0)). Text "ab" with cmds "I" returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
