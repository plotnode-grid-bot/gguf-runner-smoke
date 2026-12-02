Write bracket_depths.

It checks a string of brackets and measures how deeply each kind of bracket is nested. It returns Option of a tuple (round, square, curly) of u32.

The string may contain only these six characters: ( ) [ ] { }. Any other character, including a space, a newline, a letter, a digit or a non-ASCII character, makes the string not well formed, so the result is None.

A string is well formed when every opening bracket is closed by a closing bracket of the same kind, and brackets close in the right order: the most recently opened bracket that is still open is the one that must be closed next. A closing bracket with nothing open, a closing bracket of the wrong kind, and an opening bracket that is never closed all make the string not well formed. The empty string is well formed.

For a well formed string, the depth of one kind at a moment is the number of brackets of that kind that are open at that moment. Brackets of the other kinds do not count towards it. The result holds, for each kind, the largest depth that kind reaches anywhere in the string. A kind that never appears has maximum depth 0. The depth is checked after every opening bracket, not only at the end.

Example: "(([]))" returns Some((2, 1, 0)).

Example: "{[()()]}" returns Some((1, 1, 1)). "([)]" returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
