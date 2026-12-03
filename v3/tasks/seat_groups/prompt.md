Write seat_groups.

It seats groups of people in a theatre and returns one entry per group, in the order of groups: Some((row, seat)) when the group was seated, None when it was not. The theatre has rows rows, numbered from 0 (rows is at most 50). Each row has width seats, numbered from 0 to width - 1. The entry gives the row and the number of the first seat of the group. A group of size s takes the s seats in a row from that first seat to the right, so the group sits together in one row.

Handle the groups in order, from index 0. Each row keeps a next free seat number, which starts at 0. For a group of size s:
- If s is 0, the group is not seated (None). It changes nothing.
- Otherwise take the lowest-numbered row where the group fits, that is, where s seats are free from the next free seat to the end of the row (s <= width - next free seat). This is first fit: do not look for a tighter row. The group starts at the next free seat of that row.
- If no row has room, the group is not seated (None). This includes any group wider than width. A group that was not seated does not stop later groups: a smaller later group may still find room.

After a group is seated, the people need distance: the next free seat of that row becomes the first seat of the group plus s plus 1, so one seat stays empty after the group. If that number is more than width (the group ended at the last seat of the row), the next free seat is just width, and the row is full.

Sizes and width can be anywhere in the usize range, up to usize::MAX. Do not overflow or panic. With 0 rows or width 0, no group is seated.

Example: rows 2, width 5, groups 2, 2, 3, 1 returns Some((0, 0)), Some((0, 3)), Some((1, 0)), Some((1, 4)). The first group takes seats 0 and 1 of row 0, and seat 2 stays empty. The second takes seats 3 and 4 and fills the row. The third needs 3 seats, row 0 is full, so it goes to row 1 at seat 0, and the next free seat there is 4. The fourth takes seat 4 of row 1.

Example: rows 1, width 3, groups 4, 0, 3 returns None, None, Some((0, 0)).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
