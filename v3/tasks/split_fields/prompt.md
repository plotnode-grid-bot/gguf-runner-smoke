Write split_fields.

It takes one record line and returns Option of the list of field strings, in order. The fields are separated by commas. A field is either plain or quoted.

A plain field is written as is. It can be empty. It may hold any character except a comma and a double quote. A double quote anywhere inside a plain field makes the whole line invalid. Spaces are part of the field: nothing is trimmed, so a space in front of an opening quote makes that field plain, and then the quote is invalid.

A quoted field starts with a double quote as its very first character. It continues until a closing double quote. Inside it, a comma is an ordinary character, and two double quotes in a row stand for one double quote character in the value. A single double quote that is not part of such a pair is the closing quote. The closing quote must be followed by a comma or by the end of the line. Anything else after it makes the line invalid. If the line ends before a closing quote is found, the line is invalid. The value of a quoted field does not include the outer quotes. A quoted field can be empty (two quotes in a row at the start of a field).

Every comma outside quotes starts a new field. So a trailing comma gives a last field that is empty, and a line that is completely empty gives one empty field, not zero fields. Newline characters have no special meaning. Treat any character other than a comma and a double quote as ordinary text, including non-ASCII characters.

If the line is invalid, return None.

Example: the line a,"b,c",d gives Some(["a", "b,c", "d"]).

Example: the line "say ""hi""",x gives Some(["say \"hi\"", "x"]). The line a,b"c gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
