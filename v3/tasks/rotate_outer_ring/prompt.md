Write rotate_outer_ring.

It rotates the outer ring of a grid and returns the new grid. grid is a flat slice in row-major order: the cell in row r and column c (both counted from 0) is at index r * cols + c.

If rows * cols does not equal grid.len(), return None. Compute the product without overflow: if rows * cols does not fit in usize, that is a mismatch and the result is None. If rows or cols is 0 and the grid is empty, return Some of an empty vector (even when the other number is huge).

The outer ring is the set of cells in the first row, last row, first column and last column. List its cells in clockwise order, starting at the top-left cell: along the top row from left to right, then down the last column, then along the bottom row from right to left, then up the first column. Each corner appears once.

Rotating the ring clockwise by k steps moves the value in each ring cell to the cell k places later in this list, wrapping around from the end of the list to the start. k can be any usize, including usize::MAX. Cells that are not in the outer ring stay exactly as they are. Only the outer ring is rotated, no inner ring.

Grids with a single row or a single column have no inside, and their ring is simply the whole line:
- With one row (and cols at least 1), the ring is the row from left to right. Rotating clockwise by 1 moves each value one place to the right and the last value to the front.
- With one column (and more than one row), the ring is the column from top to bottom. Rotating clockwise by 1 moves each value one place down and the last value to the top.
- A 1 by 1 grid does not change.

Example: rows 3, cols 3, grid 1 2 3 4 5 6 7 8 9 and k 1 returns 4 1 2 7 5 3 8 9 6. The ring was 1 2 3 6 9 8 7 4, and the centre 5 stays.

Example: rows 1, cols 4, grid 1 2 3 4 and k 1 returns 4 1 2 3.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
