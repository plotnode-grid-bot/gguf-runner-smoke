Write column_align.

It takes a table of string cells, as a slice of rows where each row is a Vec of strings, and a flag right. It returns one output line per input row, in the same order, with the cells lined up in columns.

The rules:

- Rows can have different lengths. Column j (counting from 0) holds the cell j of every row that has one. A row that is too short simply has no cell in the later columns.
- The width of a column is the largest number of characters (Unicode scalar values, as given by chars().count(), not bytes) of any cell in that column. A column whose cells are all empty has width 0. Cells are never trimmed or changed, and a newline or tab inside a cell counts as one character.
- A row line is made from its own cells only, in order, joined with exactly two spaces between neighbours. Missing cells add nothing: no padding, no separator.
- If right is true, each cell is padded on the left with spaces up to its column width, so the text sits at the right edge of the column. Every cell of the row is padded, the last one too.
- If right is false, each cell is padded on the right with spaces up to its column width, except that the last cell of a row is not padded at all. So in left mode a line never gets padding spaces after its last cell. The last cell of a row means the last cell that row has, which may not be in the last column of the table.
- A row with no cells gives an empty line. An empty table gives an empty vector.

Example: rows [["a", "bcd"], ["ef", "g"]] with right false gives ["a   bcd", "ef  g"]. With right true it gives [" a  bcd", "ef    g"].

Example: rows [["ab", "c"], ["d"]] with right false gives ["ab  c", "d"]. The short row has only one cell and it is its last cell, so it gets no padding.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
