Write diff_runs.

It compares two byte slices and reports where they differ, as runs. It returns Option of a vector of pairs (start, length).

If a and b have different lengths, return None. Otherwise a position i (counted from 0) is a difference when a[i] != b[i].

A run is a stretch of positions that starts at a difference and ends at a difference. A run may contain positions that are equal, but only inside it: a run never starts or ends on an equal position. Two neighbouring differences belong to the same run when the number of equal positions between them is at most gap. So with gap 0, only differences that touch are joined. With gap 2, a difference at position 4 and the next one at position 7 are joined (two equal positions, 5 and 6, lie between them), but one at position 8 is not (three equal positions between). The joining carries on, so a chain of differences, each close enough to the next one, forms one run, even when its first and last differences are far apart.

Each run is reported as (start, length): start is the position of its first difference, and length counts all positions from the first difference to the last difference, equal positions inside the run included. Runs are listed from left to right. They never overlap.

Two equal slices, or two empty slices, give Some of an empty vector. gap can be any usize, including usize::MAX, which joins all differences into a single run.

Example: a 1, 2, 3, 4, 5, 6 and b 1, 9, 3, 9, 9, 6 with gap 1 returns Some of (1, 4). The differences are at 1, 3 and 4. With gap 0 the result is (1, 1) and (3, 2).

Example: a 1, 2 and b 1 returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
