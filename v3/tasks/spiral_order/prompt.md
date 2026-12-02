Write spiral_order.

It reads a grid in a clockwise spiral and returns the values in the order they are visited.

The grid is given as a flat slice in row-major order: the first cols values are row 0 (the top row), the next cols values are row 1, and so on. The value at row r and column c is grid[r * cols + c].

The walk starts at the bottom-left corner, which is row rows-1 and column 0. It first moves up along the left column. It keeps going in that direction until the next step would leave the grid or reach a cell it has already visited. Then it turns clockwise (up, then right, then down, then left, then up again) and goes on. It stops when every cell has been visited once. Every cell is output exactly once.

Return None if rows is 0, if cols is 0, or if rows * cols is not equal to grid.len(). Note that rows * cols can be too large for a usize. That also returns None, and it must not panic. Otherwise return Some of the values in visiting order.

Example: rows 2, cols 3 and grid 1, 2, 3, 4, 5, 6 (the rows are 1 2 3 and 4 5 6) returns Some of 4, 1, 2, 3, 6, 5. The walk goes up from 4 to 1, right to 2 and 3, down to 6, and left to 5.

Example: rows 2, cols 2 and a grid of 3 values returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
