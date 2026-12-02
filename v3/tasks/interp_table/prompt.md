Write interp_table.

It takes a table of points (a slice of (x, y) pairs of i64) and an i64 query value x, and returns Option<i64>: the y value at x, found by straight-line (linear) interpolation between the table points.

The rules, in this order:
1. If the table is empty, the result is None.
2. The x values of the table must be strictly increasing from the first point to the last: each point's x is greater than the x of the point before it. If that is false anywhere in the table, the result is None. The whole table is checked every time, even when the query x is outside the table or would not use the bad place.
3. If the query x is less than or equal to the x of the first point, the result is the y of the first point. If it is greater than or equal to the x of the last point, the result is the y of the last point. (This is clamping. A table with one point always gives that point's y.)
4. Otherwise the query x lies between two neighbouring points (x0, y0) and (x1, y1) with x0 <= x < x1. The exact answer is y0 + (y1 - y0) * (x - x0) / (x1 - x0), which is usually not a whole number. Round it to the nearest whole number. When it is exactly halfway between two whole numbers, round up (toward plus infinity), so 2.5 gives 3 and -2.5 gives -2.

The values can be anywhere in the i64 range, and the intermediate numbers (such as y1 - y0, or that difference times x - x0) can be too big for an i64, even when the final answer is not. The result never needs more than an i64.

Example: the table [(0, 0), (10, 100)] with x 5 gives Some(50). The table [(0, 0), (4, 1)] with x 2 gives Some(1), because 0.5 rounds up.

Example: the table [(0, 0), (4, -1)] with x 2 gives Some(0), because -0.5 rounds up to 0. The table [(0, 5), (0, 9)] gives None for every x.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
