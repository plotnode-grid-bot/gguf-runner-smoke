Write kv_line.

It takes a small config text and returns Option of a list of (key, value) pairs. In this task the only blank characters are the space and the tab. A carriage return is an ordinary character.

Split the text on newline characters. Process each line like this:

1. Remove blank characters from the start of the line. If nothing is left, or the first remaining character is #, the line is skipped.
2. Otherwise the line must contain an equals sign. The key is everything before the first equals sign, with blank characters removed from its end. The key must not be empty. It may contain only ASCII letters, ASCII digits, underscore, dot and hyphen. Keys are case-sensitive. A line with no equals sign, or a bad key, makes the whole result None.
3. The value starts after that first equals sign. Remove blank characters from the start of it.
4. If the value starts with a double quote, it is a quoted value. Read characters up to the closing double quote. Inside the quotes, a backslash must be followed by either a double quote or another backslash, and the pair stands for that one character. A backslash followed by anything else, or at the end of the line, is an error. Any other character, including #, = and spaces, is kept as it is. If the line ends before the closing quote, that is an error. After the closing quote, only blank characters may follow, optionally followed by a # and then anything up to the end of the line. Any other text after the closing quote is an error.
5. Otherwise it is a plain value. It ends at the first # or at the end of the line, whichever comes first. Blank characters are removed from its end. A plain value may be empty, and it may contain spaces, equals signs and backslashes (a backslash means nothing here). A double quote anywhere inside a plain value is an error. The comment after the # is not part of the value, so a double quote there is fine.

Any error makes the result None. If no error happens, the result lists each key once, in the order of the first line where it appears. When a key appears on more than one line, the last line wins: the key keeps its first position in the list, and takes the value from its last line.

Example: the text "a = 1\nb=\"x # y\" # note\n\n# skip\na=2" gives Some([("a", "2"), ("b", "x # y")]).

Example: the text "a=b\"c" gives None. The text "novalue" gives None. The empty text gives Some([]).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
